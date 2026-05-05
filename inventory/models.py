from django.db import models
from django.conf import settings


class Product(models.Model):
    PRODUCT_TYPES = (
        ('stockable', 'Stockable'),
        ('consumable', 'Consumable'),
        ('service', 'Service'),
    )
    
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=50, unique=True)
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPES, default='stockable')
    category = models.ForeignKey('ProductCategory', on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    description = models.TextField(blank=True, null=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    quantity_on_hand = models.PositiveIntegerField(default=0)
    quantity_available = models.PositiveIntegerField(default=0)
    reorder_point = models.PositiveIntegerField(default=10)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.sku} - {self.name}"
    
    @property
    def is_low_stock(self):
        return self.quantity_available <= self.reorder_point
    
    @property
    def is_out_of_stock(self):
        return self.quantity_available <= 0


class ProductCategory(models.Model):
    name = models.CharField(max_length=100)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name


class StockMove(models.Model):
    MOVE_TYPES = (
        ('in', 'Receipt'),
        ('out', 'Delivery'),
        ('internal', 'Internal Transfer'),
        ('adjustment', 'Inventory Adjustment'),
    )
    
    move_type = models.CharField(max_length=20, choices=MOVE_TYPES)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_moves')
    quantity = models.IntegerField()
    quantity_before = models.PositiveIntegerField(default=0)
    quantity_after = models.PositiveIntegerField(default=0)
    reference = models.CharField(max_length=100, blank=True, null=True)
    order = models.ForeignKey('sales.SalesOrder', on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_moves')
    source_location = models.CharField(max_length=50, blank=True, null=True)
    dest_location = models.CharField(max_length=50, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.product.sku} - {self.get_move_type_display()} ({self.quantity})"