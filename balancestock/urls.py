"""
URL configuration for balancestock project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from dashboard.views import home_view, dashboard_view
from users.views import login_view, signup_view, logout_view
from contacts.views import contact_submit, ContactListView


MODULE_INFO = {
    'orders': ('Orders', 'bi-cart3', 'Manage your sales orders and order pipeline.'),
    'quotations': ('Quotations', 'bi-receipt', 'Create and send quotations to customers.'),
    'stock-moves': ('Stock Moves', 'bi-clipboard2-check', 'Track all inventory movements and transfers.'),
    'warehouses': ('Warehouses', 'bi-building', 'Manage your warehouse locations and configurations.'),
    'invoices': ('Invoices', 'bi-file-earmark-text', 'Create, send, and track customer invoices.'),
    'payments': ('Payments', 'bi-credit-card-2-front', 'Record and manage incoming and outgoing payments.'),
    'reports': ('Reports', 'bi-graph-up', 'Generate detailed reports and analytics.'),
    'customers': ('Customers', 'bi-people', 'Manage your customer database and relationships.'),
    'vendors': ('Vendors', 'bi-truck', 'Manage your suppliers and vendor relationships.'),
}


@login_required
def coming_soon(request, module):
    info = MODULE_INFO.get(module, ('Page', 'bi-cone-striped', 'This module is coming soon.'))
    return render(request, 'coming_soon.html', {
        'module_name': info[0],
        'icon': info[1],
        'description': info[2],
    })


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('accounts/login/', login_view, name='login'),
    path('login/', login_view, name='login'),
    path('signup/', signup_view, name='signup'),
    path('accounts/signup/', signup_view, name='signup'),
    path('logout/', logout_view, name='logout'),
    path('accounts/logout/', logout_view, name='logout'),
    path('dashboard/', include('dashboard.urls')),
    path('products/', include('products.urls')),
    path('sales/', include('sales.urls')),
    path('inventory/moves/', coming_soon, {'module': 'stock-moves'}),
    path('inventory/warehouses/', coming_soon, {'module': 'warehouses'}),
    path('accounting/', include('accounting.urls')),
    path('reports/', include('reports.urls')),
    path('contacts/', include('contacts.urls')),
    path('customers/', ContactListView.as_view(), {'type': 'customer'}, name='customers_list'),
    path('vendors/', ContactListView.as_view(), {'type': 'vendor'}, name='vendors_list'),
    path('contact/', contact_submit, name='contact_submit'),
    path('ai/', include('ai_engine.urls')),
    path('settings/', include('erp_settings.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
