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

@login_required
def reports_view(request):
    """Analytics and reports (admin only)"""
    if not request.user.is_admin():
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    # Generate today's analytics if not exists
    Analytics.generate_daily_report()
    
    # Get recent analytics
    recent_analytics = Analytics.objects.all()[:30]
    
    # Summary stats
    total_revenue = Payment.objects.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    total_walkin_revenue = WalkInPayment.objects.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    grand_total = total_revenue + total_walkin_revenue
    
    context = {
        'recent_analytics': recent_analytics,
        'total_revenue': total_revenue,
        'total_walkin_revenue': total_walkin_revenue,
        'grand_total': grand_total,
    }
    
    return render(request, 'gym_app/reports.html', context)
