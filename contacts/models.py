from django.db import models
from django.db.models import Sum

class Contact(models.Model):
    CONTACT_TYPES = (
        ('customer', 'Customer'),
        ('vendor', 'Vendor'),
        ('other', 'Other'),
    )
    
    # Basic Information
    full_name = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255, blank=True, null=True)
    contact_type = models.CharField(max_length=20, choices=CONTACT_TYPES, default='customer')
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    mobile = models.CharField(max_length=50, blank=True, null=True)
    
    # Address Information
    street = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    postal_code = models.CharField(max_length=20, blank=True, null=True)
    
    # Business Information
    tax_number = models.CharField(max_length=50, blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    
    # ERP Flags
    is_customer = models.BooleanField(default=True)
    is_vendor = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} ({self.get_contact_type_display()})"
        
    @property
    def name(self):
        """Maintain backwards compatibility with existing code"""
        if self.company_name:
            return f"{self.full_name} - {self.company_name}"
        return self.full_name

    @property
    def sales_total(self):
        return self.sales_orders.filter(status='confirmed').aggregate(Sum('total_amount'))['total_amount__sum'] or 0

    @property
    def invoice_count(self):
        return self.invoices.count()

    @property
    def invoiced_total(self):
        return self.invoices.aggregate(Sum('total_amount'))['total_amount__sum'] or 0

    @property
    def payments_total(self):
        return self.payments.filter(status='confirmed').aggregate(Sum('amount'))['amount__sum'] or 0

    @property
    def balance_due(self):
        return self.invoiced_total - self.payments_total


class ContactMessage(models.Model):
    full_name = models.CharField(max_length=255)
    email = models.EmailField()
    subject = models.CharField(max_length=255)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} - {self.subject}"
