from django.db import models
from django.db.models import Sum
from django.core.validators import MinValueValidator


class ProductCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Product Category'
        verbose_name_plural = 'Product Categories'
        ordering = ['name']

    def __str__(self):
        return self.name

    def product_count(self):
        return self.products.count()


class Product(models.Model):
    PRODUCT_TYPE_CHOICES = [
        ('stockable', 'Stockable Product'),
        ('consumable', 'Consumable'),
        ('service', 'Service'),
    ]

    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products'
    )
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=100, unique=True, verbose_name='Internal Reference / SKU')
    barcode = models.CharField(max_length=100, blank=True, default='')
    description = models.TextField(blank=True, default='')
    product_type = models.CharField(
        max_length=20,
        choices=PRODUCT_TYPE_CHOICES,
        default='stockable'
    )
    cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)]
    )
    sale_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)]
    )
    stock_quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sku']),
            models.Index(fields=['product_type']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return self.name

    @property
    def is_low_stock(self):
        return self.stock_quantity <= self.reorder_level

    @property
    def total_sold_qty(self):
        return self.sales_order_lines.filter(sales_order__status='confirmed').aggregate(Sum('quantity'))['quantity__sum'] or 0

    @property
    def total_revenue_amount(self):
        return self.sales_order_lines.filter(sales_order__status='confirmed').aggregate(Sum('line_total'))['line_total__sum'] or 0
