from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator

from .models import Product, ProductCategory
from .forms import ProductForm


@login_required
def product_list(request):
    queryset = Product.objects.select_related('category').all()

    category_id = request.GET.get('category')
    product_type = request.GET.get('product_type')
    search_query = request.GET.get('search', '').strip()

    if category_id:
        queryset = queryset.filter(category_id=category_id)

    if product_type:
        queryset = queryset.filter(product_type=product_type)

    if search_query:
        queryset = queryset.filter(
            Q(name__icontains=search_query) |
            Q(sku__icontains=search_query) |
            Q(barcode__icontains=search_query)
        )

    paginator = Paginator(queryset, 20)
    page_number = request.GET.get('page')
    products = paginator.get_page(page_number)

    categories = ProductCategory.objects.annotate(
        product_count=Count('products')
    ).order_by('name')

    context = {
        'products': products,
        'categories': categories,
        'selected_category': category_id,
        'selected_type': product_type,
        'search_query': search_query,
    }
    return render(request, 'products/product_list.html', context)


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related('category'), pk=pk)
    related_products = Product.objects.filter(
        category=product.category
    ).exclude(pk=product.pk).select_related('category')[:5]

    context = {
        'product': product,
        'related_products': related_products,
    }
    return render(request, 'products/product_detail.html', context)


@login_required
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" created successfully.')
            return redirect('products:product_detail', pk=product.pk)
    else:
        form = ProductForm()

    context = {'form': form, 'title': 'Create Product'}
    return render(request, 'products/product_form.html', context)


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f'Product "{product.name}" updated successfully.')
            return redirect('products:product_detail', pk=product.pk)
    else:
        form = ProductForm(instance=product)

    context = {'form': form, 'title': 'Edit Product', 'product': product}
    return render(request, 'products/product_form.html', context)


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'Product "{product_name}" deleted successfully.')
        return redirect('products:product_list')

    context = {'product': product}
    return render(request, 'products/product_confirm_delete.html', context)
