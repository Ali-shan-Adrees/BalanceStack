from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .services import get_sales_report_data, get_accounting_report_data, get_inventory_report_data

@login_required
def sales_report(request):
    data = get_sales_report_data()
    return render(request, 'reports/sales_report.html', {'data': data})

@login_required
def accounting_report(request):
    data = get_accounting_report_data()
    return render(request, 'reports/accounting_report.html', {'data': data})

@login_required
def inventory_report(request):
    data = get_inventory_report_data()
    return render(request, 'reports/inventory_report.html', {'data': data})
