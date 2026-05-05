from django import forms
from .models import ContactMessage, Contact


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['full_name', 'email', 'subject', 'message']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'John Doe',
                'required': True,
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'john@example.com',
                'required': True,
            }),
            'subject': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'How can we help?',
                'required': True,
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control form-control-lg',
                'rows': 5,
                'placeholder': 'Tell us more...',
                'required': True,
            }),
        }

class ContactModelForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = [
            'full_name', 'company_name', 'contact_type', 'email', 'phone', 'mobile',
            'street', 'city', 'state', 'country', 'postal_code',
            'tax_number', 'website', 'notes',
            'is_customer', 'is_vendor', 'is_active'
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_type': forms.Select(attrs={'class': 'form-select'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'street': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control'}),
            'tax_number': forms.TextInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_customer': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_vendor': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        contact_type = cleaned_data.get('contact_type')
        is_customer = cleaned_data.get('is_customer')
        is_vendor = cleaned_data.get('is_vendor')

        if contact_type == 'customer' and not is_vendor:
            cleaned_data['is_customer'] = True
        elif contact_type == 'vendor' and not is_customer:
            cleaned_data['is_vendor'] = True

        return cleaned_data
