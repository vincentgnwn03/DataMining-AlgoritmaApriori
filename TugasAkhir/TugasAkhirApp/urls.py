from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

from . import views

app_name = 'TugasAkhirApp'

urlpatterns = [
    path('user_login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path("user_login/", views.user_login, name="user_login"),
    path('profile/', views.profile, name='profile'),
    path('dataset/', views.importdata, name='dataset'),
    path('apriori/', views.apriori, name='apriori'),    
    path('preprocessing/', views.preprocessing, name='preprocessing'),
    path('hasil_apriori/', views.hasil_apriori, name='hasil_apriori'),
    path('hasil_apriori/<int:process_id>/', views.detail_hasil_apriori, name='detail_hasil_apriori'),
    path('hapus_proses/<int:process_id>/', views.hapus_proses, name='hapus_proses'),



]


