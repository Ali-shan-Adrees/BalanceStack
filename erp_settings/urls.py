from django.urls import path
from . import views

app_name = 'erp_settings'

urlpatterns = [
    path('profile/', views.profile_view, name='profile'),
    path('security/', views.security_view, name='security'),
    path('billing/', views.billing_view, name='billing'),
    path('preferences/', views.preferences_view, name='preferences'),
]
