from django.db import models
from django.conf import settings

class ActivityLog(models.Model):
    MODULE_CHOICES = [
        ('sales', 'Sales'),
        ('inventory', 'Inventory'),
        ('accounting', 'Accounting'),
        ('crm', 'CRM'),
        ('ai', 'AI Assistant'),
        ('settings', 'Settings'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    module = models.CharField(max_length=50, choices=MODULE_CHOICES)
    action = models.CharField(max_length=255) # e.g., "Created Invoice #INV-001"
    description = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"[{self.module}] {self.user.username} - {self.action}"

# Create your models here.
