from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from django.http import HttpResponse
from datetime import timedelta
import csv
from sales.models import Sale, SaleItem
from inventory.models import Product

def is_admin(user):
    return user.is_staff or user.is_superuser

@login_required
@user_passes_test(is_admin)
def reports_dashboard(request):
    return render(request, 'reports/reports_dashboard.html')

@login_required
@user_passes_test(is_admin)
def sales_report(request):
    # Default to last 30 days
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    # Get date range from request
    if request.GET.get('start_date'):
        start_date = request.GET.get('start_date')
    if request.GET.get('end_date'):
        end_date = request.GET.get('end_date')
    
    # Get sales in date range
    sales = Sale.objects.filter(
        created_at__date__range=[start_date, end_date],
        status='completed'
    )
    
    # Calculate totals
    total_sales = sales.count()
    total_revenue = sales.aggregate(total=Sum('total'))['total'] or 0
    avg_sale = total_revenue / total_sales if total_sales > 0 else 0
    
    # Group by day
    sales_by_day = sales.values('created_at__date').annotate(
        total_sales=Count('id'),
        total_revenue=Sum('total')
    ).order_by('created_at__date')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'avg_sale': avg_sale,
        'sales_by_day': sales_by_day,
    }
    
    return render(request, 'reports/sales_report.html', context)

@login_required
@user_passes_test(is_admin)
def inventory_report(request):
    # Low stock products
    low_stock = Product.objects.filter(quantity__lte=F('reorder_level'), is_active=True)
    
    # Out of stock products
    out_of_stock = Product.objects.filter(quantity=0, is_active=True)
    
    # Total inventory value
    inventory_value = Product.objects.aggregate(
        total_value=Sum(F('quantity') * F('cost_price'))
    )['total_value'] or 0
    
    context = {
        'low_stock': low_stock,
        'out_of_stock': out_of_stock,
        'inventory_value': inventory_value,
    }
    
    return render(request, 'reports/inventory_report.html', context)

@login_required
@user_passes_test(is_admin)
def product_performance(request):
    # Get date range from request
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    if request.GET.get('start_date'):
        start_date = request.GET.get('start_date')
    if request.GET.get('end_date'):
        end_date = request.GET.get('end_date')
    
    # Top products by quantity sold
    top_products = Product.objects.annotate(
        total_sold=Sum('saleitem__quantity', filter=Q(saleitem__sale__created_at__date__range=[start_date, end_date])),
        total_revenue=Sum(F('saleitem__quantity') * F('saleitem__unit_price'), 
                         filter=Q(saleitem__sale__created_at__date__range=[start_date, end_date])),
        profit=Sum((F('saleitem__unit_price') - F('cost_price')) * F('saleitem__quantity'),
                  filter=Q(saleitem__sale__created_at__date__range=[start_date, end_date]))
    ).exclude(total_sold=None).order_by('-total_sold')[:10]
    
    # Underperforming products (least sold)
    underperforming_products = Product.objects.annotate(
        total_sold=Sum('saleitem__quantity', filter=Q(saleitem__sale__created_at__date__range=[start_date, end_date]))
    ).exclude(total_sold=None).order_by('total_sold')[:10]
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'top_products': top_products,
        'underperforming_products': underperforming_products,
    }
    
    return render(request, 'reports/product_performance.html', context)

@login_required
@user_passes_test(is_admin)
def export_sales_report(request):
    # Get date range from request
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    if request.GET.get('start_date'):
        start_date = request.GET.get('start_date')
    if request.GET.get('end_date'):
        end_date = request.GET.get('end_date')
    
    # Get sales in date range
    sales = Sale.objects.filter(
        created_at__date__range=[start_date, end_date],
        status='completed'
    )
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="sales_report_{start_date}_to_{end_date}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Date', 'Sale Number', 'Customer', 'Items', 'Subtotal', 'Tax', 'Discount', 'Total', 'Payment Method'])
    
    for sale in sales:
        writer.writerow([
            sale.created_at.date(),
            sale.number,
            sale.customer_name,
            sale.items.count(),
            sale.subtotal,
            sale.tax_total,
            sale.discount_total,
            sale.total,
            sale.get_payment_method_display()
        ])
    
    return response