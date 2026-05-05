from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from .models import UserProfile, UserPreference

@login_required
def profile_view(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        profile.full_name = request.POST.get('full_name')
        profile.phone_number = request.POST.get('phone_number')
        profile.company_name = request.POST.get('company_name')
        profile.bio = request.POST.get('bio')
        
        if 'profile_picture' in request.FILES:
            profile.profile_picture = request.FILES['profile_picture']
            
        profile.save()
        messages.success(request, "Profile updated successfully.")
        return redirect('erp_settings:profile')
        
    return render(request, 'erp_settings/profile.html', {'profile': profile})

@login_required
def security_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Password updated successfully.")
            return redirect('erp_settings:security')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'erp_settings/security.html', {'form': form})

@login_required
def preferences_view(request):
    prefs, created = UserPreference.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        prefs.theme = request.POST.get('theme')
        prefs.language = request.POST.get('language')
        prefs.timezone = request.POST.get('timezone')
        prefs.notifications_enabled = request.POST.get('notifications') == 'on'
        prefs.save()
        
        messages.success(request, "Preferences saved successfully.")
        return redirect('erp_settings:preferences')
        
    return render(request, 'erp_settings/preferences.html', {'prefs': prefs})

@login_required
def billing_view(request):
    return render(request, 'erp_settings/billing.html', {'title': 'Billing & Subscription'})

# Create your views here.
