from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .services import (
    get_dashboard_overview, get_sales_chart_data, get_recent_activity,
    get_invoice_status_data, get_module_usage_data, get_activity_distribution
)

@login_required
def dashboard_view(request):
    """Main dashboard view with real ERP data."""
    overview = get_dashboard_overview()
    chart_data = get_sales_chart_data()
    activities = get_recent_activity()
    invoice_status = get_invoice_status_data()
    module_usage = get_module_usage_data()
    activity_dist = get_activity_distribution()
    
    return render(request, 'dashboard/index.html', {
        'overview': overview,
        'chart_data': chart_data,
        'activities': activities,
        'invoice_status': invoice_status,
        'module_usage': module_usage,
        'activity_dist': activity_dist,
    })

def home_view(request):
    """Home/Landing page view."""
    return render(request, 'home.html')