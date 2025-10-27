from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal

from ..models import (
    User, MembershipPlan, FlexibleAccess,
    UserMembership, Payment, WalkInPayment, Analytics, AuditLog
)

# ==================== Authentication Views ====================

def login_view(request):
    """Handle user login"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            
            # Log successful login
            AuditLog.log(
                action='login',
                user=user,
                description=f'User {user.username} logged in successfully',
                severity='info',
                request=request
            )
            
            messages.success(request, f'Welcome back, {user.get_full_name()}!')
            return redirect('dashboard')
        else:
            # Log failed login attempt
            AuditLog.log(
                action='login_failed',
                description=f'Failed login attempt for username: {username}',
                severity='warning',
                request=request
            )
            
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'gym_app/login.html')


@login_required
def logout_view(request):
    """Handle user logout"""
    username = request.user.username
    
    # Log logout
    AuditLog.log(
        action='logout',
        user=request.user,
        description=f'User {username} logged out',
        severity='info',
        request=request
    )
    
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


def register_view(request):
    """Member registration"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        mobile_no = request.POST.get('mobile_no')
        address = request.POST.get('address')
        birthdate_str = request.POST.get('birthdate')
        
        # Validation
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'gym_app/register.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'gym_app/register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'gym_app/register.html')
        
        # Convert birthdate string to date object
        birthdate = None
        if birthdate_str:
            try:
                from datetime import datetime
                birthdate = datetime.strptime(birthdate_str, '%Y-%m-%d').date()
            except ValueError:
                messages.error(request, 'Invalid birthdate format.')
                return render(request, 'gym_app/register.html')
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            mobile_no=mobile_no,
            address=address,
            birthdate=birthdate,
            role='member'
        )
        
        # Log registration
        AuditLog.log(
            action='register',
            user=user,
            description=f'New member registered: {user.get_full_name()} ({user.email})',
            severity='info',
            request=request
        )
        
        messages.success(request, 'Registration successful! Please log in.')
        return redirect('login')
    
    return render(request, 'gym_app/register.html')
