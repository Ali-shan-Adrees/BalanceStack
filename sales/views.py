from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.views import View
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import JsonResponse

from products.models import Product
from .models import SalesOrder, SalesOrderLine
from .forms import SalesOrderForm, SalesOrderLineFormSet
from .services import get_order_stats
from accounting.services import create_invoice_from_order, log_transaction


# ---------------------------------------------------------------------------
# JSON API – product price lookup
# ---------------------------------------------------------------------------

@login_required
def product_price_api(request):
    """Return sale_price for a given product id (AJAX)."""
    product_id = request.GET.get('id')
    try:
        p = Product.objects.get(pk=product_id, is_active=True)
        return JsonResponse({'price': str(p.sale_price), 'name': p.name})
    except Product.DoesNotExist:
        return JsonResponse({'price': '0.00', 'name': ''}, status=404)


# ===========================================================================
#  SALES ORDERS
# ===========================================================================

@login_required
def order_list(request):
    qs = SalesOrder.objects.select_related('customer', 'created_by').all()

    search = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    if search:
        qs = qs.filter(
            Q(order_number__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(customer__company_name__icontains=search)
        )
    if status_filter:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    stats = get_order_stats()

    return render(request, 'sales/sales_order_list.html', {
        'page_obj': page_obj,
        'search': search,
        'status_filter': status_filter,
        'stats': stats,
        'status_choices': SalesOrder.STATUS_CHOICES,
    })


@login_required
def quotation_list(request):
    """List only draft orders as 'Quotations'."""
    qs = SalesOrder.objects.filter(status='draft').select_related('customer', 'created_by')

    search = request.GET.get('q', '').strip()
    if search:
        qs = qs.filter(
            Q(order_number__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(customer__company_name__icontains=search)
        )

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    stats = get_order_stats()

    return render(request, 'sales/sales_order_list.html', {
        'page_obj': page_obj,
        'search': search,
        'status_filter': 'draft',
        'stats': stats,
        'status_choices': SalesOrder.STATUS_CHOICES,
        'is_quotation_view': True,
    })


@login_required
def order_detail(request, pk):
    order = get_object_or_404(SalesOrder.objects.select_related('customer', 'created_by'), pk=pk)
    lines = order.order_lines.select_related('product').all()
    return render(request, 'sales/sales_order_detail.html', {
        'order': order,
        'lines': lines,
    })


@login_required
def order_create(request):
    if request.method == 'POST':
        form = SalesOrderForm(request.POST)
        formset = SalesOrderLineFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            order = form.save(commit=False)
            order.created_by = request.user
            order.save()
            formset.instance = order
            formset.save()
            order.recalculate_totals()
            messages.success(request, f'Sales Order {order.order_number} created successfully.')
            return redirect('sales:order_detail', pk=order.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SalesOrderForm()
        formset = SalesOrderLineFormSet()

    products = Product.objects.filter(is_active=True).order_by('name')
    return render(request, 'sales/sales_order_form.html', {
        'form': form,
        'formset': formset,
        'title': 'New Sales Order',
        'action': 'Create',
        'products': products,
    })


@login_required
def order_edit(request, pk):
    order = get_object_or_404(SalesOrder, pk=pk)
    old_status = order.status
    if request.method == 'POST':
        form = SalesOrderForm(request.POST, instance=order)
        formset = SalesOrderLineFormSet(request.POST, instance=order)
        if form.is_valid() and formset.is_valid():
            updated_order = form.save(commit=False)
            # Stock deduction handled inside model.save()
            updated_order.save()
            formset.save()
            updated_order.recalculate_totals()
            messages.success(request, f'Sales Order {order.order_number} updated.')
            return redirect('sales:order_detail', pk=order.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SalesOrderForm(instance=order)
        formset = SalesOrderLineFormSet(instance=order)

    products = Product.objects.filter(is_active=True).order_by('name')
    return render(request, 'sales/sales_order_form.html', {
        'form': form,
        'formset': formset,
        'order': order,
        'title': f'Edit {order.order_number}',
        'action': 'Update',
        'products': products,
    })


@login_required
def order_delete(request, pk):
    order = get_object_or_404(SalesOrder, pk=pk)
    if request.method == 'POST':
        num = order.order_number
        order.delete()
        messages.success(request, f'Sales Order {num} deleted.')
        return redirect('sales:order_list')
    return render(request, 'sales/sales_order_confirm_delete.html', {'order': order})


@login_required
def order_confirm(request, pk):
    """Quick-confirm a sales order (deducts stock)."""
    order = get_object_or_404(SalesOrder, pk=pk)
    if order.status != 'draft':
        messages.warning(request, 'Only draft orders can be confirmed.')
    else:
        order.status = 'confirmed'
        order.save()
        log_transaction('sales_order', 'Confirmed', order.order_number, f"Order {order.order_number} confirmed — stock updated.", request.user)
        messages.success(request, f'Order {order.order_number} confirmed — stock updated.')
    return redirect('sales:order_detail', pk=pk)


@login_required
def order_to_invoice(request, pk):
    """Generate an invoice from a confirmed sales order."""
    order = get_object_or_404(SalesOrder, pk=pk)
    try:
        invoice = create_invoice_from_order(order, request.user)
        messages.success(request, f"Invoice {invoice.invoice_number} generated from Order {order.order_number}")
        return redirect('accounting:invoice_detail', pk=invoice.pk)
    except Exception as e:
        messages.error(request, f"Error generating invoice: {str(e)}")
        return redirect('sales:order_detail', pk=pk)
