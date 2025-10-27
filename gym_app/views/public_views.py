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

# ==================== Public Views ====================

def home(request):
    """Homepage - displays available plans and walk-in options"""
    context = {
        'membership_plans': MembershipPlan.objects.filter(is_active=True),
        'walk_in_passes': FlexibleAccess.objects.filter(is_active=True),
    }
    return render(request, 'gym_app/home.html', context)


def about(request):
    """About page"""
    return render(request, 'gym_app/about.html')
