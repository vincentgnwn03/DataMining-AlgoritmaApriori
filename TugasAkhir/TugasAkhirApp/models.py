from django.conf import settings
from django.contrib.auth.models import AbstractUser, User
from django.db import models


class CustomUser(AbstractUser):
    class Meta:
        db_table = 'user'



class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column='id_user')
    image = models.ImageField(default='images/user1.png', upload_to='profile_pics')

    def __str__(self):
        return f'{self.user.username} Profile'
    class Meta:
        db_table = 'Profile'


class Dataset(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='datasets', db_column='id_user')
    file = models.FileField(upload_to='datasets/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Dataset uploaded at {self.uploaded_at}"
    class Meta:
        db_table = 'Dataset'

class Transaksi(models.Model): 
    tanggal = models.DateField()
    jasa = models.TextField()
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE,related_name='transaksi',null=True,blank=True, db_column='id_dataset' )

    def __str__(self):
        return f"{self.tanggal} - {self.jasa}"

    class Meta:
        db_table = 'Transaksi'
        verbose_name = "Transaksi"
        verbose_name_plural = "Transaksi"
        ordering = ['-tanggal']
        

class AprioriProcess(models.Model):
    transaksi = models.ForeignKey(Transaksi, on_delete=models.CASCADE, related_name='apriori_process', null=True, blank=True, db_column='id_transaksi')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    min_support = models.FloatField(default=0.5)
    min_confidence = models.FloatField(default=0.5)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Apriori Process {self.id} ({self.created_at.strftime('%Y-%m-%d %H:%M:%S')})"
    class Meta:
        db_table = 'AprioriProcess'
      


class CandidateItemset(models.Model):
    apriori_process = models.ForeignKey(AprioriProcess, on_delete=models.CASCADE, related_name='candidate_itemsets', db_column='id_aprioriprocess')
    level = models.PositiveIntegerField()  # 1, 2, 3, ...
    itemset = models.JSONField()  # list of items
    count = models.PositiveIntegerField()
    support = models.FloatField()
    valid = models.BooleanField()

    def __str__(self):
        return f"C{self.level}: {self.itemset}"
    class Meta:
        db_table = 'CandidateItemset'
      
class FrequentItemset(models.Model):
    apriori_process = models.ForeignKey(AprioriProcess, on_delete=models.CASCADE, related_name='frequent_itemsets' ,db_column='id_aprioriprocess')
    level = models.PositiveIntegerField()  # 1, 2, 3, ...
    itemset = models.JSONField()
    count = models.PositiveIntegerField()
    support = models.FloatField()

    def __str__(self):
        return f"F{self.level}: {self.itemset}"
    class Meta:
        db_table = 'FrequentItemset'
      
    
class ConfidenceRule(models.Model):
    apriori_process = models.ForeignKey(AprioriProcess, on_delete=models.CASCADE, related_name='confidence_rules', db_column='id_aprioriprocess')
    antecedent = models.JSONField()
    consequent = models.JSONField()
    support_union = models.FloatField()
    support_antecedent = models.FloatField()
    confidence = models.FloatField()
    lift = models.FloatField()
    level = models.PositiveIntegerField()

    def __str__(self):
        return f"ConfidenceRule: {self.antecedent} -> {self.consequent} (Conf: {self.confidence:.2f})"
    class Meta:
        db_table = 'ConfidenceRule'
      
    
class AssociationRule(models.Model):
    apriori_process = models.ForeignKey(AprioriProcess, on_delete=models.CASCADE, related_name='association_rules', db_column='id_aprioriprocess')
    antecedent = models.JSONField()
    consequent = models.JSONField()
    support = models.FloatField()
    confidence = models.FloatField()
    lift = models.FloatField()
    korelasi_rule = models.CharField(max_length=10)  # Positif / Negatif
    analisa = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Rule: {self.antecedent} -> {self.consequent}"
    class Meta:
        db_table = 'AssociationRule'
      