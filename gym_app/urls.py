from django.urls import path

# Import views from your modularized structure
from .views.public_views import home, about
from .views.auth_views import login_view, logout_view, register_view
from .views.dashboard_views import dashboard
from .views.membership_views import membership_plans_view, subscribe_plan
from .views.walkin_views import walkin_purchase, walkin_confirm
from .views.admin_views import reports_view, audit_trail_view, members_list, member_detail, create_staff_view
from .views.plan_views import manage_plans_view

urlpatterns = [
    # Public pages
    path('', home, name='home'),
    path('about/', about, name='about'),
    
    # Authentication
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('register/', register_view, name='register'),
    
    # Dashboard (role-based)
    path('dashboard/', dashboard, name='dashboard'),
    
    # Membership management
    path('plans/', membership_plans_view, name='membership_plans'),
    path('plans/subscribe/<int:plan_id>/', subscribe_plan, name='subscribe_plan'),
    
    # Walk-in management (staff/admin)
    path('walkin/', walkin_purchase, name='walkin_purchase'),
    path('walkin/confirm/', walkin_confirm, name='walkin_confirm'),
    
    # Reports & Analytics (admin)
    path('reports/', reports_view, name='reports'),
    path('audit-trail/', audit_trail_view, name='audit_trail'),
    path('manage-plans/', manage_plans_view, name='manage_plans'),
    
    # Member management (admin/staff)
    path('members/', members_list, name='members_list'),
    path('members/<int:user_id>/', member_detail, name='member_detail'),
    path('create-staff/', create_staff_view, name='create_staff'),
]
