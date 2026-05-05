from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.contrib import messages

User = get_user_model()
from django.conf import settings


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'login.html')


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        errors = {}
        
        if User.objects.filter(username=username).exists():
            errors['username'] = 'Username already exists.'
        
        if User.objects.filter(email=email).exists():
            errors['email'] = 'Email already registered.'
        
        if password != confirm_password:
            errors['confirm_password'] = 'Passwords do not match.'
        
        if len(password) < 8:
            errors['password'] = 'Password must be at least 8 characters.'
        
        if errors:
            for field, error in errors.items():
                messages.error(request, error)
            return render(request, 'signup.html', {
                'username': username,
                'email': email
            })
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        
        messages.success(request, 'Account created successfully! Please login.')
        return redirect('login')
    
    return render(request, 'signup.html')


@login_required
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')