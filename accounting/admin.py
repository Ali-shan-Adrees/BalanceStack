from django.contrib import admin
from .models import Account, Invoice, InvoiceLine, Payment, JournalEntry, JournalEntryLine, TransactionLog

class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 0

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'customer', 'invoice_date', 'status', 'total_amount')
    list_filter = ('status', 'invoice_date')
    search_fields = ('invoice_number', 'customer__full_name')
    inlines = [InvoiceLineInline]

@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'account_type', 'balance', 'is_active')
    list_filter = ('account_type', 'is_active')
    search_fields = ('code', 'name')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_number', 'customer', 'amount', 'payment_method', 'status', 'payment_date')
    list_filter = ('status', 'payment_method', 'payment_date')
    search_fields = ('payment_number', 'customer__full_name')

class JournalEntryLineInline(admin.TabularInline):
    model = JournalEntryLine
    extra = 0

@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ('entry_number', 'date', 'reference', 'description')
    list_filter = ('date',)
    search_fields = ('entry_number', 'reference', 'description')
    inlines = [JournalEntryLineInline]

@admin.register(TransactionLog)
class TransactionLogAdmin(admin.ModelAdmin):
    list_display = ('module_name', 'action', 'reference_id', 'timestamp')
    list_filter = ('module_name', 'timestamp')
