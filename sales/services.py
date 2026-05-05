"""
Sales Services – business logic layer for sales orders.
"""

from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta

from .models import SalesOrder


# ---------------------------------------------------------------------------
# Dashboard helpers
# ---------------------------------------------------------------------------

def get_sales_dashboard_stats():
    """Return aggregated stats for the main dashboard."""
    today = timezone.now().date()
    month_start = today.replace(day=1)

    total_orders = SalesOrder.objects.count()

    monthly_revenue = (
        SalesOrder.objects
        .filter(order_date__gte=month_start, status__in=['confirmed', 'delivered'])
        .aggregate(total=Sum('total_amount'))['total'] or 0
    )

    recent_orders = (
        SalesOrder.objects
        .select_related('customer')
        .order_by('-created_at')[:5]
    )

    return {
        'total_orders': total_orders,
        'monthly_revenue': monthly_revenue,
        'recent_orders': recent_orders,
    }


def get_order_stats():
    """Statistics for the sales order list page."""
    return {
        'total': SalesOrder.objects.count(),
        'draft': SalesOrder.objects.filter(status='draft').count(),
        'confirmed': SalesOrder.objects.filter(status='confirmed').count(),
        'delivered': SalesOrder.objects.filter(status='delivered').count(),
        'cancelled': SalesOrder.objects.filter(status='cancelled').count(),
    }


# ---------------------------------------------------------------------------
# Inventory helpers
# ---------------------------------------------------------------------------

def validate_stock_availability(order_lines_data):
    """
    Check if requested quantities are available before confirming an order.
    Returns list of error strings; empty list means OK.
    """
    errors = []
    for line in order_lines_data:
        product = line.get('product')
        qty = line.get('quantity', 0)
        if product and product.product_type == 'stockable':
            if product.stock_quantity < qty:
                errors.append(
                    f"Insufficient stock for '{product.name}': "
                    f"requested {qty}, available {product.stock_quantity}."
                )
    return errors
