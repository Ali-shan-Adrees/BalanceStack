from datetime import datetime, timedelta
from decimal import Decimal
from django.db.models import Sum, Count, Q, F, Avg
from django.db.models.functions import TruncMonth, TruncDate
from django.utils import timezone

from sales.models import SalesOrder
from accounting.models import Invoice, Payment, Account, JournalEntry
from products.models import Product
from contacts.models import Contact

def calculate_percentage_change(current, previous):
    """Calculate percentage change between two values."""
    if previous == 0:
        return 100 if current > 0 else 0
    return round(((current - previous) / previous) * 100, 2)

def get_dashboard_overview(filter_type='month'):
    """Calculate real ERP analytics."""
    today = timezone.now().date()
    start_date = today - timedelta(days=30) # Default to last 30 days
    
    # Counts
    total_customers = Contact.objects.filter(is_customer=True, is_active=True).count()
    total_products = Product.objects.filter(is_active=True).count()
    total_quotations = SalesOrder.objects.filter(status='draft').count()
    total_orders = SalesOrder.objects.filter(status='confirmed').count()
    total_invoices = Invoice.objects.count()
    total_payments = Payment.objects.filter(status='confirmed').count()
    total_accounts = Account.objects.count()
    total_entries = JournalEntry.objects.count()
    
    total_revenue = Payment.objects.filter(status='confirmed').aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
    pending_invoices = Invoice.objects.exclude(status='paid').count()
    low_stock_products = Product.objects.filter(stock_quantity__lte=F('reorder_level')).count()
    
    # KPI Widgets data
    total_receivables = Invoice.objects.filter(status='posted').aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0')
    # Collection rate = (Total Paid Invoices / Total Invoices) * 100
    all_inv_count = Invoice.objects.count()
    paid_inv_count = Invoice.objects.filter(status='paid').count()
    collection_rate = (paid_inv_count / all_inv_count * 100) if all_inv_count > 0 else 0
    
    return {
        'counts': {
            'customers': total_customers,
            'products': total_products,
            'quotations': total_quotations,
            'orders': total_orders,
            'invoices': total_invoices,
            'payments': total_payments,
            'accounts': total_accounts,
            'entries': total_entries,
            'revenue': total_revenue,
            'pending_invoices': pending_invoices,
            'low_stock': low_stock_products,
        },
        'kpis': {
            'collection_rate': round(collection_rate, 1),
            'total_receivables': total_receivables,
            'overdue_invoices': Invoice.objects.filter(status='posted', due_date__lt=today).count(),
            'avg_order_value': SalesOrder.objects.aggregate(Avg('total_amount'))['total_amount__avg'] or 0,
        }
    }

def get_sales_chart_data():
    """Monthly Revenue data for charts."""
    # Last 6 months
    labels = []
    values = []
    today = timezone.now().date()
    for i in range(5, -1, -1):
        month_date = today - timedelta(days=i*30)
        month_label = month_date.strftime('%b')
        labels.append(month_label)
        
        month_revenue = Payment.objects.filter(
            status='confirmed',
            payment_date__month=month_date.month,
            payment_date__year=month_date.year
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        values.append(float(month_revenue))
        
    return {'labels': labels, 'values': values}

def get_recent_activity(limit=10):
    """Get latest ERP activities."""
    activities = []
    
    # Recent Quotations
    quotes = SalesOrder.objects.filter(status='draft').order_by('-created_at')[:limit]
    for q in quotes:
        activities.append({
            'type': 'Quotation',
            'ref': q.order_number,
            'desc': f"For {q.customer.full_name}",
            'amount': q.total_amount,
            'time': q.created_at
        })
        
    # Recent Invoices
    invs = Invoice.objects.order_by('-created_at')[:limit]
    for i in invs:
        activities.append({
            'type': 'Invoice',
            'ref': i.invoice_number,
            'desc': f"For {i.customer.full_name}",
            'amount': i.total_amount,
            'time': i.created_at
        })
        
    # Recent Payments
    pays = Payment.objects.order_by('-created_at')[:limit]
    for p in pays:
        activities.append({
            'type': 'Payment',
            'ref': p.payment_number,
            'desc': f"From {p.customer.full_name}",
            'amount': p.amount,
            'time': p.created_at
        })
        
    activities.sort(key=lambda x: x['time'], reverse=True)
    return activities[:limit]

def get_invoice_status_data():
    """Distribution of invoice statuses."""
    data = Invoice.objects.values('status').annotate(count=Count('id'))
    labels = [d['status'].title() for d in data]
    values = [d['count'] for d in data]
    return {'labels': labels, 'values': values}

def get_module_usage_data():
    """Simulated module usage based on object counts."""
    return {
        'labels': ['Sales', 'Inventory', 'Accounting', 'CRM'],
        'values': [
            SalesOrder.objects.count(),
            Product.objects.count(),
            Invoice.objects.count() + Payment.objects.count(),
            Contact.objects.count()
        ]
    }

def get_activity_distribution():
    """Get activity distribution from ActivityLog."""
    from core.models import ActivityLog
    data = ActivityLog.objects.values('module').annotate(count=Count('id'))
    # Fill defaults if no data
    if not data:
        return {'labels': ['Sales', 'Accounting', 'AI'], 'values': [0, 0, 0]}
    
    labels = [dict(ActivityLog.MODULE_CHOICES).get(d['module'], d['module']) for d in data]
    values = [d['count'] for d in data]
    return {'labels': labels, 'values': values}