from django.contrib import admin
from .models import Contact, ContactMessage

@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'company_name', 'email', 'contact_type', 'is_customer', 'is_vendor', 'is_active')
    list_filter = ('contact_type', 'is_customer', 'is_vendor', 'is_active')
    search_fields = ('full_name', 'company_name', 'email', 'phone')
    list_per_page = 20

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'subject', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    search_fields = ('full_name', 'email', 'subject')

