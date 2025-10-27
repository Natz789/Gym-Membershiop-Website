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

# ==================== Dashboard Views ====================

@login_required
def dashboard(request):
    """Role-based dashboard"""
    user = request.user
    
    # Redirect based on role
    if user.is_admin():
        return admin_dashboard(request)
    elif user.role == 'staff':
        return staff_dashboard(request)
    else:
        return member_dashboard(request)


@login_required
def admin_dashboard(request):
    """Admin dashboard with full analytics"""
    if not request.user.is_admin():
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    # Get today's stats
    today = date.today()
    
    # Active memberships
    active_memberships = UserMembership.objects.filter(
        status='active',
        end_date__gte=today
    ).count()
    
    # Total members
    total_members = User.objects.filter(role='member').count()
    
    # Today's revenue
    today_member_sales = Payment.objects.filter(
        payment_date__date=today
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    today_walkin_sales = WalkInPayment.objects.filter(
        payment_date__date=today
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    today_revenue = today_member_sales + today_walkin_sales
    
    # This month's revenue
    month_start = today.replace(day=1)
    month_member_sales = Payment.objects.filter(
        payment_date__date__gte=month_start
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    month_walkin_sales = WalkInPayment.objects.filter(
        payment_date__date__gte=month_start
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    month_revenue = month_member_sales + month_walkin_sales
    
    # Recent payments
    recent_payments = Payment.objects.select_related('user', 'membership__plan')[:10]
    recent_walkins = WalkInPayment.objects.select_related('pass_type')[:10]
    
    # Expiring soon (next 7 days)
    expiring_soon = UserMembership.objects.filter(
        status='active',
        end_date__range=[today, today + timedelta(days=7)]
    ).select_related('user', 'plan')[:10]
    
    context = {
        'active_memberships': active_memberships,
        'total_members': total_members,
        'today_revenue': today_revenue,
        'month_revenue': month_revenue,
        'recent_payments': recent_payments,
        'recent_walkins': recent_walkins,
        'expiring_soon': expiring_soon,
    }
    
    return render(request, 'gym_app/dashboard_admin.html', context)


@login_required
def staff_dashboard(request):
    """Staff dashboard - similar to admin but limited"""
    if not request.user.is_staff_or_admin():
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    today = date.today()
    
    # Today's transactions
    today_payments = Payment.objects.filter(
        payment_date__date=today
    ).count()
    
    today_walkins = WalkInPayment.objects.filter(
        payment_date__date=today
    ).count()
    
    # Today's revenue
    today_member_sales = Payment.objects.filter(
        payment_date__date=today
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    today_walkin_sales = WalkInPayment.objects.filter(
        payment_date__date=today
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    today_revenue = today_member_sales + today_walkin_sales
    
    # Recent activity
    recent_payments = Payment.objects.select_related('user', 'membership__plan')[:10]
    recent_walkins = WalkInPayment.objects.select_related('pass_type')[:10]
    
    # Expiring soon
    expiring_soon = UserMembership.objects.filter(
        status='active',
        end_date__range=[today, today + timedelta(days=7)]
    ).select_related('user', 'plan')[:10]
    
    # Available membership plans
    membership_plans = MembershipPlan.objects.filter(is_active=True)
    
    context = {
        'today_payments': today_payments,
        'today_walkins': today_walkins,
        'today_revenue': today_revenue,
        'recent_payments': recent_payments,
        'recent_walkins': recent_walkins,
        'expiring_soon': expiring_soon,
        'membership_plans': membership_plans,
    }
    
    return render(request, 'gym_app/dashboard_staff.html', context)


@login_required
def member_dashboard(request):
    """Member dashboard - view own membership status"""
    user = request.user
    
    # Get current membership
    current_membership = UserMembership.objects.filter(
        user=user,
        status='active'
    ).select_related('plan').first()
    
    # Payment history
    payment_history = Payment.objects.filter(
        user=user
    ).select_related('membership__plan').order_by('-payment_date')[:10]
    
    # All memberships (history)
    all_memberships = UserMembership.objects.filter(
        user=user
    ).select_related('plan').order_by('-start_date')
    
    context = {
        'current_membership': current_membership,
        'payment_history': payment_history,
        'all_memberships': all_memberships,
    }
    
    return render(request, 'gym_app/dashboard_member.html', context)