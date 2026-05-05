from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import ContactForm


def contact_submit(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Thank you! Your message has been sent. We will get back to you soon.')
            return redirect('home')
    else:
        form = ContactForm()
    return render(request, 'home.html', {'contact_form': form})

from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from .models import Contact
from .forms import ContactModelForm

class ContactListView(LoginRequiredMixin, ListView):
    model = Contact
    template_name = 'contacts/contact_list.html'
    context_object_name = 'contacts'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Search
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(full_name__icontains=search_query) |
                Q(company_name__icontains=search_query) |
                Q(email__icontains=search_query)
            )
            
        # Filter
        contact_type = self.request.GET.get('type') or self.kwargs.get('type')
        if contact_type == 'customer':
            queryset = queryset.filter(is_customer=True)
        elif contact_type == 'vendor':
            queryset = queryset.filter(is_vendor=True)
            
        return queryset
        
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('search', '')
        context['current_filter'] = self.request.GET.get('type') or self.kwargs.get('type') or 'all'
        return context

class ContactDetailView(LoginRequiredMixin, DetailView):
    model = Contact
    template_name = 'contacts/contact_detail.html'
    context_object_name = 'contact'

class ContactCreateView(LoginRequiredMixin, CreateView):
    model = Contact
    form_class = ContactModelForm
    template_name = 'contacts/contact_form.html'
    success_url = reverse_lazy('contacts:contact_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Contact created successfully.')
        return super().form_valid(form)
        
    def form_invalid(self, form):
        messages.error(self.request, 'Please correct the errors below.')
        return super().form_invalid(form)

class ContactUpdateView(LoginRequiredMixin, UpdateView):
    model = Contact
    form_class = ContactModelForm
    template_name = 'contacts/contact_form.html'
    
    def get_success_url(self):
        return reverse_lazy('contacts:contact_detail', kwargs={'pk': self.object.pk})
        
    def form_valid(self, form):
        messages.success(self.request, 'Contact updated successfully.')
        return super().form_valid(form)
        
    def form_invalid(self, form):
        messages.error(self.request, 'Please correct the errors below.')
        return super().form_invalid(form)

class ContactDeleteView(LoginRequiredMixin, DeleteView):
    model = Contact
    template_name = 'contacts/contact_confirm_delete.html'
    success_url = reverse_lazy('contacts:contact_list')
    
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Contact deleted successfully.')
        return super().delete(request, *args, **kwargs)
