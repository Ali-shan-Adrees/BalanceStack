from django import forms
from django.forms import inlineformset_factory

from contacts.models import Contact
from products.models import Product
from .models import SalesOrder, SalesOrderLine


FIELD_CLASS = 'form-control form-control-sm'
SELECT_CLASS = 'form-select form-select-sm'


class SalesOrderForm(forms.ModelForm):
    class Meta:
        model = SalesOrder
        fields = ['customer', 'order_date', 'status', 'notes']
        widgets = {
            'customer': forms.Select(attrs={'class': SELECT_CLASS}),
            'order_date': forms.DateInput(attrs={'class': FIELD_CLASS, 'type': 'date'}),
            'status': forms.Select(attrs={'class': SELECT_CLASS}),
            'notes': forms.Textarea(attrs={'class': FIELD_CLASS, 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].queryset = Contact.objects.filter(is_customer=True, is_active=True)
        self.fields['customer'].empty_label = '— Select Customer —'


class SalesOrderLineForm(forms.ModelForm):
    class Meta:
        model = SalesOrderLine
        fields = ['product', 'description', 'quantity', 'unit_price', 'tax_percentage']
        widgets = {
            'product': forms.Select(attrs={
                'class': f'{SELECT_CLASS} product-select',
            }),
            'description': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'Description'}),
            'quantity': forms.NumberInput(attrs={
                'class': f'{FIELD_CLASS} qty-field',
                'step': '0.01',
                'min': '0.01',
            }),
            'unit_price': forms.NumberInput(attrs={
                'class': f'{FIELD_CLASS} price-field',
                'step': '0.01',
                'min': '0',
            }),
            'tax_percentage': forms.NumberInput(attrs={
                'class': f'{FIELD_CLASS} tax-field',
                'step': '0.01',
                'min': '0',
                'max': '100',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(is_active=True).order_by('name')
        self.fields['product'].empty_label = '— Select Product —'
        self.fields['description'].required = False


SalesOrderLineFormSet = inlineformset_factory(
    SalesOrder,
    SalesOrderLine,
    form=SalesOrderLineForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
