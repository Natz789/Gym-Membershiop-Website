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

# ==================== Membership Management ====================

@login_required
def membership_plans_view(request):
    """View all available membership plans"""
    plans = MembershipPlan.objects.filter(is_active=True)
    
    # If member, show if they have active membership
    current_membership = None
    if request.user.role == 'member':
        current_membership = UserMembership.objects.filter(
            user=request.user,
            status='active'
        ).first()
    
    context = {
        'plans': plans,
        'current_membership': current_membership,
    }
    
    return render(request, 'gym_app/membership_plans.html', context)


@login_required
def subscribe_plan(request, plan_id):
    """Subscribe to a membership plan"""
    if request.user.role != 'member':
        messages.error(request, 'Only members can subscribe to plans.')
        return redirect('membership_plans')
    
    plan = get_object_or_404(MembershipPlan, id=plan_id, is_active=True)
    
    # Check if user already has active membership
    active_membership = UserMembership.objects.filter(
        user=request.user,
        status='active'
    ).first()
    
    if active_membership:
        messages.warning(request, 'You already have an active membership.')
        return redirect('member_dashboard')
    
    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')
        reference_no = request.POST.get('reference_no', '')
        
        # Create membership
        membership = UserMembership.objects.create(
            user=request.user,
            plan=plan,
            start_date=date.today(),
            status='active'
        )
        
        # Create payment record
        payment = Payment.objects.create(
            user=request.user,
            membership=membership,
            amount=plan.price,
            method=payment_method,
            reference_no=reference_no,
            payment_date=timezone.now()
        )
        
        # Log subscription
        AuditLog.log(
            action='membership_created',
            user=request.user,
            description=f'Subscribed to {plan.name} - ₱{plan.price}',
            severity='info',
            request=request,
            model_name='UserMembership',
            object_id=membership.id,
            object_repr=str(membership),
            plan_name=plan.name,
            amount=float(plan.price)
        )
        
        # Log payment
        AuditLog.log(
            action='payment_received',
            user=request.user,
            description=f'Payment received: ₱{plan.price} via {payment_method}',
            severity='info',
            request=request,
            model_name='Payment',
            object_id=payment.id,
            object_repr=str(payment),
            amount=float(plan.price),
            payment_method=payment_method
        )
        
        messages.success(request, f'Successfully subscribed to {plan.name}!')
        return redirect('dashboard')
    
    context = {
        'plan': plan,
    }
    
    return render(request, 'gym_app/subscribe_plan.html', context)



# ==================== Member Management (Admin/Staff) ====================

@login_required
def members_list(request):
    """List all members (admin/staff only)"""
    if not request.user.is_staff_or_admin():
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    members = User.objects.filter(role='member').order_by('-date_joined')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        members = members.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(mobile_no__icontains=search_query)
        )
    
    context = {
        'members': members,
        'search_query': search_query,
    }
    
    return render(request, 'gym_app/members_list.html', context)


@login_required
def create_staff_view(request):
    """Create staff user (admin only)"""
    if not request.user.is_admin():
        AuditLog.log(
            action='unauthorized_access',
            user=request.user,
            description='Attempted to create staff user',
            severity='warning',
            request=request
        )
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        mobile_no = request.POST.get('mobile_no')
        
        # Validation
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'gym_app/create_staff.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'gym_app/create_staff.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'gym_app/create_staff.html')
        
        # Create staff user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            mobile_no=mobile_no,
            role='staff',
            is_staff=True  # Django staff permission
        )
        
        # Log staff creation
        AuditLog.log(
            action='user_created',
            user=request.user,
            description=f'Created staff user: {user.get_full_name()} ({user.email})',
            severity='info',
            request=request,
            model_name='User',
            object_id=user.id,
            object_repr=str(user)
        )
        
        messages.success(request, f'Staff user {username} created successfully!')
        return redirect('members_list')
    
    return render(request, 'gym_app/create_staff.html')


@login_required
def member_detail(request, user_id):
    """View member details (admin/staff only)"""
    if not request.user.is_staff_or_admin():
        # Log unauthorized access
        AuditLog.log(
            action='unauthorized_access',
            user=request.user,
            description=f'Attempted to access member detail for user_id: {user_id}',
            severity='warning',
            request=request
        )
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    member = get_object_or_404(User, id=user_id, role='member')
    
    # Get memberships
    memberships = UserMembership.objects.filter(
        user=member
    ).select_related('plan').order_by('-start_date')
    
    # Get payments
    payments = Payment.objects.filter(
        user=member
    ).select_related('membership__plan').order_by('-payment_date')
    
    context = {
        'member': member,
        'memberships': memberships,
        'payments': payments,
    }
    
    return render(request, 'gym_app/member_detail.html', context)