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

# ==================== Walk-in Management ====================

@login_required
def walkin_purchase(request):
    """Process walk-in pass purchase (staff/admin only)"""
    if not request.user.is_staff_or_admin():
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        pass_id = request.POST.get('pass_id')
        customer_name = request.POST.get('customer_name', '')
        mobile_no = request.POST.get('mobile_no', '')
        payment_method = request.POST.get('payment_method')
        reference_no = request.POST.get('reference_no', '')
        
        pass_type = get_object_or_404(FlexibleAccess, id=pass_id, is_active=True)
        
        # Store in session for confirmation
        request.session['pending_walkin'] = {
            'pass_id': pass_id,
            'pass_name': pass_type.name,
            'customer_name': customer_name,
            'mobile_no': mobile_no,
            'amount': str(pass_type.price),
            'payment_method': payment_method,
            'reference_no': reference_no,
        }
        
        return redirect('walkin_confirm')
    
    passes = FlexibleAccess.objects.filter(is_active=True)
    recent_walkins = WalkInPayment.objects.select_related('pass_type')[:10]
    
    context = {
        'passes': passes,
        'recent_walkins': recent_walkins,
    }
    
    return render(request, 'gym_app/walkin_purchase.html', context)


@login_required
def walkin_confirm(request):
    """Confirm walk-in payment (staff/admin only)"""
    if not request.user.is_staff_or_admin():
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    pending = request.session.get('pending_walkin')
    if not pending:
        messages.error(request, 'No pending transaction.')
        return redirect('walkin_purchase')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'confirm':
            pass_type = get_object_or_404(FlexibleAccess, id=pending['pass_id'], is_active=True)
            
            # Create walk-in payment
            walkin_payment = WalkInPayment.objects.create(
                pass_type=pass_type,
                customer_name=pending['customer_name'],
                mobile_no=pending['mobile_no'],
                amount=pass_type.price,
                method=pending['payment_method'],
                reference_no=pending['reference_no'],
                payment_date=timezone.now()
            )
            
            # Log walk-in sale
            AuditLog.log(
                action='walkin_sale',
                user=request.user,
                description=f'Walk-in sale: {pass_type.name} - ₱{pass_type.price} to {pending["customer_name"] or "Anonymous"}',
                severity='info',
                request=request,
                model_name='WalkInPayment',
                object_id=walkin_payment.id,
                object_repr=str(walkin_payment),
                pass_name=pass_type.name,
                amount=float(pass_type.price),
                customer=pending['customer_name'] or 'Anonymous',
                payment_method=pending['payment_method']
            )
            
            # Clear session
            del request.session['pending_walkin']
            
            messages.success(request, f'Walk-in pass sold successfully! (₱{pass_type.price})')
            return redirect('walkin_purchase')
        else:
            # Cancel
            del request.session['pending_walkin']
            messages.info(request, 'Transaction cancelled.')
            return redirect('walkin_purchase')
    
    context = {
        'pending': pending,
    }
    
    return render(request, 'gym_app/walkin_confirm.html', context)
