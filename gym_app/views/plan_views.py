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
# ==================== Plan Management Views ====================

@login_required
def manage_plans_view(request):
    """Manage membership plans and walk-in passes (admin/staff only)"""
    if not request.user.is_staff_or_admin():
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        plan_type = request.POST.get('plan_type')
        plan_id = request.POST.get('plan_id')
        
        if action == 'add':
            name = request.POST.get('name')
            duration_days = request.POST.get('duration_days')
            price = request.POST.get('price')
            description = request.POST.get('description', '')
            
            if plan_type == 'membership':
                plan = MembershipPlan.objects.create(
                    name=name,
                    duration_days=duration_days,
                    price=price,
                    description=description
                )
                AuditLog.log(
                    action='plan_created',
                    user=request.user,
                    description=f'Created membership plan: {name}',
                    request=request
                )
                messages.success(request, f'Membership plan "{name}" created successfully!')
            else:
                pass_obj = FlexibleAccess.objects.create(
                    name=name,
                    duration_days=duration_days,
                    price=price,
                    description=description
                )
                AuditLog.log(
                    action='plan_created',
                    user=request.user,
                    description=f'Created walk-in pass: {name}',
                    request=request
                )
                messages.success(request, f'Walk-in pass "{name}" created successfully!')
        
        elif action == 'edit':
            name = request.POST.get('name')
            duration_days = request.POST.get('duration_days')
            price = request.POST.get('price')
            description = request.POST.get('description', '')
            
            if plan_type == 'membership':
                plan = get_object_or_404(MembershipPlan, id=plan_id)
                plan.name = name
                plan.duration_days = duration_days
                plan.price = price
                plan.description = description
                plan.save()
                AuditLog.log(
                    action='plan_updated',
                    user=request.user,
                    description=f'Updated membership plan: {name}',
                    request=request
                )
                messages.success(request, f'Membership plan "{name}" updated successfully!')
            else:
                pass_obj = get_object_or_404(FlexibleAccess, id=plan_id)
                pass_obj.name = name
                pass_obj.duration_days = duration_days
                pass_obj.price = price
                pass_obj.description = description
                pass_obj.save()
                AuditLog.log(
                    action='plan_updated',
                    user=request.user,
                    description=f'Updated walk-in pass: {name}',
                    request=request
                )
                messages.success(request, f'Walk-in pass "{name}" updated successfully!')
        
        elif action == 'toggle':
            if plan_type == 'membership':
                plan = get_object_or_404(MembershipPlan, id=plan_id)
                plan.is_active = not plan.is_active
                plan.save()
                status = 'activated' if plan.is_active else 'deactivated'
                messages.success(request, f'Plan "{plan.name}" {status}!')
            else:
                pass_obj = get_object_or_404(FlexibleAccess, id=plan_id)
                pass_obj.is_active = not pass_obj.is_active
                pass_obj.save()
                status = 'activated' if pass_obj.is_active else 'deactivated'
                messages.success(request, f'Pass "{pass_obj.name}" {status}!')
        
        elif action == 'delete':
            if not request.user.is_admin():
                messages.error(request, 'Only admins can delete plans.')
                return redirect('manage_plans')
            
            if plan_type == 'membership':
                plan = get_object_or_404(MembershipPlan, id=plan_id)
                plan_name = plan.name
                plan.delete()
                AuditLog.log(
                    action='plan_deleted',
                    user=request.user,
                    description=f'Deleted membership plan: {plan_name}',
                    severity='warning',
                    request=request
                )
                messages.success(request, f'Plan "{plan_name}" deleted!')
            else:
                pass_obj = get_object_or_404(FlexibleAccess, id=plan_id)
                pass_name = pass_obj.name
                pass_obj.delete()
                AuditLog.log(
                    action='plan_deleted',
                    user=request.user,
                    description=f'Deleted walk-in pass: {pass_name}',
                    severity='warning',
                    request=request
                )
                messages.success(request, f'Pass "{pass_name}" deleted!')
        
        return redirect('manage_plans')
    
    context = {
        'membership_plans': MembershipPlan.objects.all().order_by('-duration_days'),
        'walkin_passes': FlexibleAccess.objects.all().order_by('duration_days'),
    }
    
    return render(request, 'gym_app/manage_plans.html', context)