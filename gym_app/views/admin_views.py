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


# ==================== Audit Trail Views ====================

@login_required
def audit_trail_view(request):
    """View audit trail (admin only)"""
    if not request.user.is_admin():
        AuditLog.log(
            action='unauthorized_access',
            user=request.user,
            description='Attempted to access audit trail',
            severity='warning',
            request=request
        )
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    # Filters
    action_filter = request.GET.get('action', '')
    user_filter = request.GET.get('user', '')
    severity_filter = request.GET.get('severity', '')
    days_filter = request.GET.get('days', '7')
    
    # Base query
    logs = AuditLog.objects.all().select_related('user')
    
    # Apply filters
    if action_filter:
        logs = logs.filter(action=action_filter)
    
    if user_filter:
        logs = logs.filter(user__username__icontains=user_filter)
    
    if severity_filter:
        logs = logs.filter(severity=severity_filter)
    
    if days_filter:
        try:
            days = int(days_filter)
            from datetime import timedelta
            start_date = timezone.now() - timedelta(days=days)
            logs = logs.filter(timestamp__gte=start_date)
        except ValueError:
            pass
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(logs, 50)  # 50 logs per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get unique actions for filter dropdown
    actions = AuditLog.ACTION_CHOICES
    
    context = {
        'page_obj': page_obj,
        'actions': actions,
        'action_filter': action_filter,
        'user_filter': user_filter,
        'severity_filter': severity_filter,
        'days_filter': days_filter,
    }
    
    return render(request, 'gym_app/audit_trail.html', context)
