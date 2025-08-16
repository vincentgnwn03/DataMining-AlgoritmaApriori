from django.contrib import admin
from TugasAkhirApp.models import (AprioriProcess, AssociationRule,
                                  CandidateItemset, ConfidenceRule, CustomUser,
                                  FrequentItemset, Transaksi)

from .models import Dataset

admin.site.register(CustomUser)
admin.site.register(Dataset)
admin.site.register(Transaksi)
admin.site.register(AprioriProcess)
admin.site.register(CandidateItemset)
admin.site.register(FrequentItemset)
admin.site.register(ConfidenceRule)
admin.site.register(AssociationRule)