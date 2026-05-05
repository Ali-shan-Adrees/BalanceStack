from django.contrib import admin
from .models import ProductCategory, Product


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'product_count', 'created_at']
    search_fields = ['name']
    ordering = ['name']

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'sku', 'category', 'product_type',
        'cost_price', 'sale_price', 'stock_quantity',
        'is_active', 'created_at'
    ]
    list_filter = ['product_type', 'is_active', 'category']
    search_fields = ['name', 'sku', 'barcode']
    list_editable = ['stock_quantity', 'sale_price']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'
