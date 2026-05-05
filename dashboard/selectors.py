from django.db.models import QuerySet, Sum, Count, F
from django.utils import timezone

from sales.models import SalesOrder
from accounting.models import Invoice, Payment
from products.models import Product
from contacts.models import Contact


def get_sales_orders_qs(start_date=None, end_date=None):
    """Get sales orders queryset with filters."""
    qs = SalesOrder.objects.select_related('customer', 'created_by')
    
    if start_date and end_date:
        qs = qs.filter(order_date__gte=start_date, order_date__lte=end_date)
    elif start_date:
        qs = qs.filter(order_date__gte=start_date)
    elif end_date:
        qs = qs.filter(order_date__lte=end_date)
    
    return qs


def get_invoices_qs(start_date=None, end_date=None):
    """Get invoices queryset with filters."""
    qs = Invoice.objects.select_related('partner', 'order', 'created_by')
    
    if start_date and end_date:
        qs = qs.filter(issue_date__gte=start_date, issue_date__lte=end_date)
    elif start_date:
        qs = qs.filter(issue_date__gte=start_date)
    elif end_date:
        qs = qs.filter(issue_date__lte=end_date)
    
    return qs


def get_payments_qs(start_date=None, end_date=None):
    """Get payments queryset with filters."""
    qs = Payment.objects.select_related('partner', 'invoice', 'created_by')
    
    if start_date and end_date:
        qs = qs.filter(payment_date__gte=start_date, payment_date__lte=end_date)
    elif start_date:
        qs = qs.filter(payment_date__gte=start_date)
    elif end_date:
        qs = qs.filter(payment_date__lte=end_date)
    
    return qs


def get_products_qs():
    """Get products queryset."""
    return Product.objects.filter(is_active=True)


def get_contacts_qs(contact_type=None):
    """Get contacts queryset."""
    qs = Contact.objects.filter(is_active=True, is_customer=True)
    
    if contact_type:
        qs = qs.filter(contact_type=contact_type)
    
    return qs


def get_customers_with_orders():
    """Get customers who have placed orders."""
    return get_contacts_qs('customer').annotate(
        order_count=Count('sales_orders'),
        total_spent=Sum('sales_orders__total_amount')
    ).filter(order_count__gt=0)


def get_low_stock_products():
    """Get products below reorder point."""
    from django.db.models import F
    
    return get_products_qs().filter(
        stock_quantity__lte=F('reorder_level')
    ).order_by('stock_quantity')


def get_overdue_invoices():
    """Get overdue invoices."""
    today = timezone.now().date()
    return get_invoices_qs().filter(
        status='posted',
        due_date__lt=today
    )


def get_recent_orders(limit=10):
    """Get recent sales orders."""
    return get_sales_orders_qs().order_by('-created_at')[:limit]


def get_recent_stock_moves(limit=10):
    """Get recent stock moves."""
    from inventory.models import StockMove
    return StockMove.objects.select_related('product').order_by('-created_at')[:limit]