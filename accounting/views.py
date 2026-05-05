from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum

from .models import Invoice, Payment, Account, JournalEntry, JournalEntryLine, TransactionLog
from .forms import (
    AccountForm, InvoiceForm, InvoiceLineFormSet, PaymentForm, 
    JournalEntryForm, JournalEntryLineFormSet
)
from .services import post_invoice, register_payment, post_journal_entry, seed_default_accounts

# ===========================================================================
#  CHART OF ACCOUNTS
# ===========================================================================

class AccountListView(LoginRequiredMixin, ListView):
    model = Account
    template_name = 'accounting/account_list.html'
    context_object_name = 'accounts'
    
    def get_queryset(self):
        # Auto-seed if empty
        if not Account.objects.exists():
            seed_default_accounts()
        qs = Account.objects.all()
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(name__icontains=q) | qs.filter(code__icontains=q)
        return qs

class AccountDetailView(LoginRequiredMixin, DetailView):
    model = Account
    template_name = 'accounting/account_detail.html'
    context_object_name = 'account'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['recent_lines'] = self.object.journal_lines.select_related('journal_entry').order_by('-journal_entry__date')[:20]
        return context

class AccountCreateView(LoginRequiredMixin, CreateView):
    model = Account
    form_class = AccountForm
    template_name = 'accounting/account_form.html'
    success_url = reverse_lazy('accounting:account_list')

class AccountUpdateView(LoginRequiredMixin, UpdateView):
    model = Account
    form_class = AccountForm
    template_name = 'accounting/account_form.html'
    success_url = reverse_lazy('accounting:account_list')

# ===========================================================================
#  JOURNAL ENTRIES
# ===========================================================================

class JournalEntryListView(LoginRequiredMixin, ListView):
    model = JournalEntry
    template_name = 'accounting/journal_entry_list.html'
    context_object_name = 'entries'
    paginate_by = 15

class JournalEntryDetailView(LoginRequiredMixin, DetailView):
    model = JournalEntry
    template_name = 'accounting/journal_entry_detail.html'
    context_object_name = 'entry'

class JournalEntryCreateView(LoginRequiredMixin, CreateView):
    model = JournalEntry
    form_class = JournalEntryForm
    template_name = 'accounting/journal_entry_form.html'
    success_url = reverse_lazy('accounting:journal_entry_list')

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['lines'] = JournalEntryLineFormSet(self.request.POST)
        else:
            data['lines'] = JournalEntryLineFormSet()
        return data

    def form_valid(self, form):
        context = self.get_context_data()
        lines = context['lines']
        with transaction.atomic():
            form.instance.created_by = self.request.user
            self.object = form.save()
            if lines.is_valid():
                lines.instance = self.object
                lines.save()
                
                # Check for "Post Immediately" button
                if 'post' in self.request.POST:
                    try:
                        post_journal_entry(self.object, self.request.user)
                        messages.success(self.request, f"Journal Entry {self.object.entry_number} posted successfully.")
                    except ValueError as e:
                        messages.error(self.request, f"Entry saved as draft but failed to post: {str(e)}")
            else:
                return self.form_invalid(form)
        return super().form_valid(form)

class JournalEntryUpdateView(LoginRequiredMixin, UpdateView):
    model = JournalEntry
    form_class = JournalEntryForm
    template_name = 'accounting/journal_entry_form.html'
    success_url = reverse_lazy('accounting:journal_entry_list')

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['lines'] = JournalEntryLineFormSet(self.request.POST, instance=self.object)
        else:
            data['lines'] = JournalEntryLineFormSet(instance=self.object)
        return data

    def form_valid(self, form):
        if self.object.status == 'posted':
            messages.error(self.request, "Cannot edit a posted journal entry.")
            return redirect('accounting:journal_entry_detail', pk=self.object.pk)
            
        context = self.get_context_data()
        lines = context['lines']
        with transaction.atomic():
            self.object = form.save()
            if lines.is_valid():
                lines.save()
                if 'post' in self.request.POST:
                    try:
                        post_journal_entry(self.object, self.request.user)
                        messages.success(self.request, f"Journal Entry {self.object.entry_number} posted.")
                    except ValueError as e:
                        messages.error(self.request, str(e))
            else:
                return self.form_invalid(form)
        return super().form_valid(form)

def post_journal_entry_view(request, pk):
    entry = get_object_or_404(JournalEntry, pk=pk)
    try:
        post_journal_entry(entry, request.user)
        messages.success(request, f"Journal Entry {entry.entry_number} posted successfully.")
    except ValueError as e:
        messages.error(request, str(e))
    return redirect('accounting:journal_entry_detail', pk=pk)

# ===========================================================================
#  INVOICES & PAYMENTS
# ===========================================================================

class InvoiceListView(LoginRequiredMixin, ListView):
    model = Invoice
    template_name = 'accounting/invoice_list.html'
    context_object_name = 'invoices'
    paginate_by = 15

class InvoiceDetailView(LoginRequiredMixin, DetailView):
    model = Invoice
    template_name = 'accounting/invoice_detail.html'
    context_object_name = 'invoice'

class InvoiceCreateView(LoginRequiredMixin, CreateView):
    model = Invoice
    form_class = InvoiceForm
    template_name = 'accounting/invoice_form.html'
    success_url = reverse_lazy('accounting:invoice_list')

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['lines'] = InvoiceLineFormSet(self.request.POST)
        else:
            data['lines'] = InvoiceLineFormSet()
        return data

    def form_valid(self, form):
        context = self.get_context_data()
        lines = context['lines']
        with transaction.atomic():
            form.instance.created_by = self.request.user
            self.object = form.save()
            if lines.is_valid():
                lines.instance = self.object
                lines.save()
                # Recalculate totals
                from .models import InvoiceLine
                inv_lines = self.object.lines.all()
                self.object.subtotal = sum(l.line_total for l in inv_lines)
                self.object.tax_amount = sum(l.line_total * l.tax_percentage / 100 for l in inv_lines)
                self.object.total_amount = self.object.subtotal + self.object.tax_amount
                self.object.save()
        return super().form_valid(form)

def post_invoice_view(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    try:
        post_invoice(invoice, request.user)
        messages.success(request, f"Invoice {invoice.invoice_number} posted successfully.")
    except Exception as e:
        messages.error(request, str(e))
    return redirect('accounting:invoice_detail', pk=pk)

class PaymentListView(LoginRequiredMixin, ListView):
    model = Payment
    template_name = 'accounting/payment_list.html'
    context_object_name = 'payments'
    paginate_by = 15

class PaymentCreateView(LoginRequiredMixin, CreateView):
    model = Payment
    form_class = PaymentForm
    template_name = 'accounting/payment_form.html'
    success_url = reverse_lazy('accounting:payment_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        try:
            register_payment(self.object, self.request.user)
            messages.success(self.request, f"Payment {self.object.payment_number} registered.")
        except Exception as e:
            messages.warning(self.request, str(e))
        return response
