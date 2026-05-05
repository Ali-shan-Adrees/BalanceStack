from django.db.models import Sum, Count, F
from sales.models import SalesOrder, SalesOrderLine
from accounting.models import Invoice, Payment, Account
from products.models import Product
from contacts.models import Contact

def get_sales_report_data():
    return {
        'total_sales': SalesOrder.objects.filter(status='confirmed').aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
        'by_customer': Contact.objects.filter(is_customer=True).annotate(
            total_spent=Sum('sales_orders__total_amount')
        ).order_by('-total_spent')[:10],
        'by_product': Product.objects.annotate(
            total_sold=Sum('sales_order_lines__quantity'),
            total_revenue=Sum('sales_order_lines__line_total')
        ).order_by('-total_revenue')[:10],
    }

def get_accounting_report_data():
    return {
        'total_revenue': Payment.objects.filter(status='confirmed').aggregate(Sum('amount'))['amount__sum'] or 0,
        'unpaid_invoices': Invoice.objects.exclude(status='paid').order_by('due_date'),
        'account_balances': Account.objects.all(),
    }

def get_inventory_report_data():
    return {
        'valuation': Product.objects.annotate(
            val=F('stock_quantity') * F('cost_price')
        ).aggregate(Sum('val'))['val__sum'] or 0,
        'low_stock': Product.objects.filter(stock_quantity__lte=F('reorder_level')),
        'stock_levels': Product.objects.all().order_by('stock_quantity'),
    }
