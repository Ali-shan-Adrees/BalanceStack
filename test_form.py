import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'balancestock.settings')
django.setup()

from contacts.forms import ContactModelForm
form = ContactModelForm(data={'full_name': 'New Customer', 'contact_type': 'customer', 'is_customer': True, 'is_active': True})
if form.is_valid():
    print("Form is valid")
else:
    print("Form is invalid:", form.errors)
