from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from django.http import JsonResponse
from sales.models import Sale
from inventory.models import Product, StockMovement
from datetime import timedelta
import json

def is_admin(user):
    return user.is_staff or user.is_superuser

@login_required
def index(request):
    if is_admin(request.user):
        return redirect('admin_dashboard')
    else:
        return redirect('staff_dashboard')

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    # Calculate date ranges
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    # Today's sales metrics
    today_sales = Sale.objects.filter(created_at__date=today, status='completed')
    today_revenue = today_sales.aggregate(total=Sum('total'))['total'] or 0
    today_orders = today_sales.count()
    
    # Weekly metrics
    weekly_sales = Sale.objects.filter(created_at__date__gte=week_ago, status='completed')
    weekly_revenue = weekly_sales.aggregate(total=Sum('total'))['total'] or 0
    
    # Monthly metrics
    monthly_sales = Sale.objects.filter(created_at__date__gte=month_ago, status='completed')
    monthly_revenue = monthly_sales.aggregate(total=Sum('total'))['total'] or 0
    
    # Low stock products
    low_stock_products = Product.objects.filter(quantity__lte=F('reorder_level'), is_active=True)
    low_stock_count = low_stock_products.count()
    
    # Top selling products (last 7 days)
    top_products = Product.objects.annotate(
        total_sold=Sum('saleitem__quantity', filter=Q(saleitem__sale__created_at__gte=week_ago))
    ).exclude(total_sold=None).order_by('-total_sold')[:5]
    
    # Sales data for charts
    sales_data = []
    for i in range(7):
        date = today - timedelta(days=6-i)
        daily_sales = Sale.objects.filter(created_at__date=date, status='completed').aggregate(
            total=Sum('total')
        )['total'] or 0
        sales_data.append({
            'date': date.strftime('%Y-%m-%d'),
            'total': float(daily_sales)
        })
    
    context = {
        'today_revenue': today_revenue,
        'today_orders': today_orders,
        'weekly_revenue': weekly_revenue,
        'monthly_revenue': monthly_revenue,
        'low_stock_count': low_stock_count,
        'low_stock_products': low_stock_products[:5],
        'top_products': top_products,
        'sales_data': json.dumps(sales_data),
    }
    
    return render(request, 'core/admin_dashboard.html', context)

@login_required
def staff_dashboard(request):
    # Calculate date ranges
    today = timezone.now().date()
    
    # Today's sales metrics for this cashier
    today_sales = Sale.objects.filter(
        created_at__date=today, 
        status='completed',
        cashier=request.user
    )
    today_revenue = today_sales.aggregate(total=Sum('total'))['total'] or 0
    today_orders = today_sales.count()
    
    # Recent sales
    recent_sales = Sale.objects.filter(cashier=request.user).order_by('-created_at')[:5]
    
    context = {
        'today_revenue': today_revenue,
        'today_orders': today_orders,
        'recent_sales': recent_sales,
    }
    
    return render(request, 'core/staff_dashboard.html', context)

def handler404(request, exception):
    return render(request, 'core/404.html', status=404)

def handler500(request):
    return render(request, 'core/500.html', status=500)

from .models import BusinessSettings
from .forms import BusinessSettingsForm

# Add this function to your existing views
@login_required
@user_passes_test(is_admin)
def business_settings_view(request):
    try:
        # Get or create the business settings instance
        settings_instance = BusinessSettings.objects.first()
        if not settings_instance:
            settings_instance = BusinessSettings.objects.create(name="Business Management System")
    except:
        settings_instance = None

    if request.method == 'POST':
        form = BusinessSettingsForm(request.POST, request.FILES, instance=settings_instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Business settings updated successfully!')
            return redirect('business_settings')
    else:
        form = BusinessSettingsForm(instance=settings_instance)

    context = {
        'form': form,
        'settings': settings_instance,
    }
    return render(request, 'core/business_settings.html', context)

# core/views.py - Add these views
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import User, UserProfile
from .forms import CustomUserCreationForm, CustomUserChangeForm, UserProfileForm, PasswordChangeForm
from django.contrib.auth import get_user_model
User = get_user_model()

@login_required
@user_passes_test(is_admin)
def user_list(request):
    users = User.objects.all().order_by('-date_joined')
    
    # Filter by role if provided
    role_filter = request.GET.get('role')
    if role_filter:
        users = users.filter(profile__role=role_filter)
    
    # Search functionality
    search_query = request.GET.get('q')
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'users': page_obj,
        'role_filter': role_filter,
        'search_query': search_query,
        'role_choices': UserProfile.ROLE_CHOICES,
    }
    return render(request, 'core/user_list.html', context)


@login_required
@user_passes_test(is_admin)
def user_create(request):
    if request.method == 'POST':
        user_form = CustomUserCreationForm(request.POST)
        profile_form = UserProfileForm(request.POST, request.FILES)
        
        if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save()
            profile = profile_form.save(commit=False)
            profile.user = user
            profile.save()
            
            messages.success(request, f'User {user.username} created successfully!')
            return redirect('user_list')
    else:
        user_form = CustomUserCreationForm()
        profile_form = UserProfileForm()
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
    }
    return render(request, 'core/user_form.html', context)

@login_required
@user_passes_test(is_admin)
def user_edit(request, pk):
    user = get_object_or_404(User, pk=pk)
    profile = get_object_or_404(UserProfile, user=user)
    
    if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save()              # creates users.CustomUser
            profile = profile_form.save(commit=False)
            profile.user = user                  # links UserProfile to correct user
            profile.save()

            messages.success(request, f'User {user.username} created successfully!')
            return redirect('user_list')
    else:
        user_form = CustomUserChangeForm(instance=user)
        profile_form = UserProfileForm(instance=profile)
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'user': user,
    }
    return render(request, 'core/user_form.html', context)

@login_required
@user_passes_test(is_admin)
def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        if user == request.user:
            messages.error(request, 'You cannot delete your own account!')
        else:
            username = user.username
            user.delete()
            messages.success(request, f'User {username} deleted successfully!')
        return redirect('user_list')
    
    context = {'user': user}
    return render(request, 'core/user_confirm_delete.html', context)

@login_required
def profile_view(request):
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    if request.method == 'POST':
        user_form = CustomUserChangeForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('profile_view')
    else:
        user_form = CustomUserChangeForm(instance=user)
        profile_form = UserProfileForm(instance=profile)
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
    }
    return render(request, 'core/profile.html', context)

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile_view')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    
    context = {'form': form}
    return render(request, 'core/change_password.html', context)