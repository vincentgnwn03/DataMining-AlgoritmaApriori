from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from TugasAkhirApp import views

urlpatterns = [
    
    path('', views.login, name='login'),
    path('admin/', admin.site.urls),
    path('logout/', views.user_logout, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('user_login/', views.user_login, name='user_login'),
    path('', include('TugasAkhirApp.urls')), 
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)