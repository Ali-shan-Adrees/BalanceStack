from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.utils import timezone
import uuid


def generate_order_number():
    """Generate unique sales order number like SO-2026-0001."""
    from django.db.models import Max
    year = timezone.now().year
    prefix = f"SO-{year}-"
    last = SalesOrder.objects.filter(order_number__startswith=prefix).aggregate(Max('order_number'))
    last_num = last['order_number__max']
    if last_num:
        try:
            seq = int(last_num.split('-')[-1]) + 1
        except (ValueError, IndexError):
            seq = 1
    else:
        seq = 1
    return f"{prefix}{seq:04d}"


class SalesOrder(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    order_number = models.CharField(max_length=50, unique=True, editable=False)
    customer = models.ForeignKey(
        'contacts.Contact',
        on_delete=models.PROTECT,
        related_name='sales_orders',
        limit_choices_to={'is_customer': True},
    )
    order_date = models.DateField(default=timezone.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')

    # Financials
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    notes = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sales_orders_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Sales Order'
        verbose_name_plural = 'Sales Orders'

    def __str__(self):
        return f"{self.order_number} – {self.customer.full_name}"

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = generate_order_number()
        is_new = self.pk is None
        old_status = None
        if not is_new:
            try:
                old_status = SalesOrder.objects.get(pk=self.pk).status
            except SalesOrder.DoesNotExist:
                pass
        super().save(*args, **kwargs)
        # Deduct stock when order is confirmed
        if self.status == 'confirmed' and old_status != 'confirmed':
            self._deduct_stock()

    def _deduct_stock(self):
        """Reduce product stock quantities when order is confirmed."""
        for line in self.order_lines.all():
            product = line.product
            if product.product_type == 'stockable':
                deduction = int(line.quantity)
                if product.stock_quantity >= deduction:
                    product.stock_quantity -= deduction
                    product.save(update_fields=['stock_quantity'])

    def recalculate_totals(self):
        """Recalculate subtotal, tax and total from lines."""
        lines = self.order_lines.all()
        subtotal = sum(line.line_total for line in lines)
        tax_amount = sum(
            (line.line_total * line.tax_percentage / 100) for line in lines
        )
        self.subtotal = subtotal
        self.tax_amount = tax_amount
        self.total_amount = subtotal + tax_amount
        self.save(update_fields=['subtotal', 'tax_amount', 'total_amount'])

    def get_status_badge_class(self):
        mapping = {
            'draft': 'secondary',
            'confirmed': 'primary',
            'delivered': 'success',
            'cancelled': 'danger',
        }
        return mapping.get(self.status, 'secondary')


class SalesOrderLine(models.Model):
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name='order_lines')
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='sales_order_lines',
    )
    description = models.CharField(max_length=500, blank=True, default='')
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1,
        validators=[MinValueValidator(0.01)],
    )
    unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    tax_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    line_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.sales_order.order_number} – {self.product.name}"

    def save(self, *args, **kwargs):
        self.line_total = self.quantity * self.unit_price
        super().save(*args, **kwargs)