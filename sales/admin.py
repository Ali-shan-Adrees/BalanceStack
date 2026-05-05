from django.contrib import admin
from .models import SalesOrder, SalesOrderLine


class SalesOrderLineInline(admin.TabularInline):
    model = SalesOrderLine
    extra = 0
    fields = ['product', 'description', 'quantity', 'unit_price', 'tax_percentage', 'line_total']
    readonly_fields = ['line_total']


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = [
        'order_number', 'customer', 'order_date',
        'status', 'subtotal', 'tax_amount', 'total_amount',
    ]
    list_filter = ['status', 'order_date']
    search_fields = ['order_number', 'customer__full_name', 'customer__company_name']
    ordering = ['-order_date']
    readonly_fields = ['order_number', 'subtotal', 'tax_amount', 'total_amount', 'created_at', 'updated_at']
    inlines = [SalesOrderLineInline]
    fieldsets = (
        ('Order Info', {'fields': ('order_number', 'customer', 'order_date', 'status')}),
        ('Financials', {'fields': ('subtotal', 'tax_amount', 'total_amount')}),
        ('Notes & Tracking', {'fields': ('notes', 'created_by', 'created_at', 'updated_at')}),
    )


@admin.register(SalesOrderLine)
class SalesOrderLineAdmin(admin.ModelAdmin):
    list_display = ['sales_order', 'product', 'quantity', 'unit_price', 'tax_percentage', 'line_total']
    search_fields = ['sales_order__order_number', 'product__name']
    ordering = ['sales_order', 'id']
