from django.db import transaction
from django.db.models import F
from .models import Account, JournalEntry, JournalEntryLine, TransactionLog, Invoice, Payment
from decimal import Decimal
from core.utils import log_activity

def log_transaction(module, action, ref_id, desc, user):
    TransactionLog.objects.create(
        module_name=module,
        action=action,
        reference_id=ref_id,
        description=desc,
        created_by=user
    )
    # Map accounting modules to ActivityLog modules
    module_map = {
        'sales_order': 'sales',
        'invoice': 'accounting',
        'payment': 'accounting',
        'journal': 'accounting'
    }
    log_activity(user, module_map.get(module, 'accounting'), f"{action}: {ref_id}", desc)

@transaction.atomic
def post_journal_entry(entry, user):
    """Post a journal entry and update account balances."""
    if entry.status == 'posted':
        raise ValueError("Journal entry is already posted.")
    
    # 1. Validate rules
    lines = entry.lines.all()
    if lines.count() < 2:
        raise ValueError("Journal entry must have at least 2 lines.")
    
    total_debit = sum(line.debit for line in lines)
    total_credit = sum(line.credit for line in lines)
    
    if total_debit != total_credit:
        raise ValueError(f"Total Debit ({total_debit}) must equal Total Credit ({total_credit}).")
    
    if total_debit == 0:
        raise ValueError("Journal entry cannot have zero totals.")

    # 2. Update Account Balances
    for line in lines:
        account = line.account
        if line.debit > 0:
            account.balance = F('balance') + line.debit
        if line.credit > 0:
            account.balance = F('balance') - line.credit
        account.save()
    
    # 3. Update Entry Status
    entry.status = 'posted'
    entry.total_debit = total_debit
    entry.total_credit = total_credit
    entry.save()
    
    log_transaction('journal', 'Posted', entry.entry_number, f"Journal Entry {entry.entry_number} posted.", user)
    return entry

@transaction.atomic
def create_invoice_from_order(order, user):
    """Generate a draft invoice from a confirmed sales order."""
    invoice = Invoice.objects.create(
        customer=order.customer,
        sales_order=order,
        invoice_date=order.order_date,
        due_date=order.order_date + Decimal('30'), # Default 30 days
        subtotal=order.subtotal,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        created_by=user
    )
    
    # Copy lines
    from .models import InvoiceLine
    for o_line in order.order_lines.all():
        InvoiceLine.objects.create(
            invoice=invoice,
            product=o_line.product,
            description=o_line.description or f"Sales of {o_line.product.name}",
            quantity=o_line.quantity,
            unit_price=o_line.unit_price,
            tax_percentage=o_line.tax_percentage,
            line_total=o_line.line_total
        )
    
    log_transaction('invoice', 'Created', invoice.invoice_number, f"Invoice {invoice.invoice_number} created from Order {order.order_number}.", user)
    return invoice

@transaction.atomic
def post_invoice(invoice, user):
    """Post invoice and create auto journal entry."""
    if invoice.status != 'draft':
        return invoice
        
    invoice.status = 'posted'
    invoice.save()
    
    # Auto Journal Entry: Dr Accounts Receivable / Cr Sales Revenue
    try:
        ar_account = Account.objects.get(code='1200') # Accounts Receivable
        sales_account = Account.objects.get(code='4000') # Sales Revenue
        
        entry = JournalEntry.objects.create(
            date=invoice.invoice_date,
            reference=invoice.invoice_number,
            description=f"Automated Entry for Invoice {invoice.invoice_number}",
            created_by=user
        )
        JournalEntryLine.objects.create(journal_entry=entry, account=ar_account, debit=invoice.total_amount, credit=0)
        JournalEntryLine.objects.create(journal_entry=entry, account=sales_account, debit=0, credit=invoice.total_amount)
        
        post_journal_entry(entry, user)
    except Account.DoesNotExist:
        pass # Handle missing accounts gracefully for now
        
    log_transaction('invoice', 'Posted', invoice.invoice_number, f"Invoice {invoice.invoice_number} posted and ledger updated.", user)
    return invoice

@transaction.atomic
def register_payment(payment, user):
    """Confirm payment and create auto journal entry."""
    if payment.status != 'draft':
        return payment
        
    payment.status = 'confirmed'
    payment.save()
    
    # If linked to invoice, check if fully paid
    if payment.invoice:
        if payment.invoice.amount_due <= 0:
            payment.invoice.status = 'paid'
            payment.invoice.save()
            
    # Auto Journal Entry: Dr Cash/Bank / Cr Accounts Receivable
    try:
        cash_account = Account.objects.get(code='1000') # Cash/Bank
        ar_account = Account.objects.get(code='1200') # Accounts Receivable
        
        entry = JournalEntry.objects.create(
            date=payment.payment_date,
            reference=payment.payment_number,
            description=f"Automated Entry for Payment {payment.payment_number}",
            created_by=user
        )
        JournalEntryLine.objects.create(journal_entry=entry, account=cash_account, debit=payment.amount, credit=0)
        JournalEntryLine.objects.create(journal_entry=entry, account=ar_account, debit=0, credit=payment.amount)
        
        post_journal_entry(entry, user)
    except Account.DoesNotExist:
        pass
        
    log_transaction('payment', 'Confirmed', payment.payment_number, f"Payment {payment.payment_number} confirmed and ledger updated.", user)
    return payment

def seed_default_accounts():
    """Create basic Chart of Accounts if empty."""
    defaults = [
        ('1000', 'Cash & Bank', 'asset'),
        ('1200', 'Accounts Receivable', 'asset'),
        ('1300', 'Inventory', 'asset'),
        ('2000', 'Accounts Payable', 'liability'),
        ('3000', 'Owner Equity', 'equity'),
        ('4000', 'Sales Revenue', 'income'),
        ('5000', 'Cost of Goods Sold', 'expense'),
        ('6000', 'Operating Expenses', 'expense'),
    ]
    for code, name, acc_type in defaults:
        Account.objects.get_or_create(code=code, defaults={'name': name, 'account_type': acc_type})
