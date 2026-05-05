import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'balancestock.settings')
django.setup()

from contacts.forms import ContactModelForm

form_data = {
    'full_name': 'Test Contact',
    'contact_type': 'customer',
    'is_customer': True,
    'is_active': True,
}

form = ContactModelForm(data=form_data)
print("Is valid:", form.is_valid())
if not form.is_valid():
    print("Errors:", form.errors)
