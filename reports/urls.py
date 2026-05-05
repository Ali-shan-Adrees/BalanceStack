from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('sales/', views.sales_report, name='sales_report'),
    path('revenue/', views.accounting_report, name='accounting_report'),
    path('inventory/', views.inventory_report, name='inventory_report'),
]
