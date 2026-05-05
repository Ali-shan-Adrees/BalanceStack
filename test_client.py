import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'balancestock.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model

User = get_user_model()
user = User.objects.first()
if not user:
    user = User.objects.create_user(username='testuser', password='password')

client = Client(HTTP_HOST='127.0.0.1')
client.force_login(user)

response = client.post('/contacts/create/', {
    'full_name': 'Integration Test Contact',
    'contact_type': 'customer',
    'is_customer': 'on',
    'is_active': 'on'
})

print("Status Code:", response.status_code)
if response.status_code == 200:
    print("Form errors:", response.context.get('form').errors if response.context and 'form' in response.context else "No form errors")
elif response.status_code == 302:
    print("Redirected to:", response.url)

from contacts.models import Contact
print("Total contacts:", Contact.objects.count())
print("Latest contact:", Contact.objects.last().full_name if Contact.objects.exists() else "None")
