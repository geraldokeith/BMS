from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db import transaction
from django.utils import timezone
from django.template.loader import render_to_string
from django.http import HttpResponse
from django.contrib.auth import get_user_model
User = get_user_model()
#from weasyprint import HTML
import tempfile
import json
from .models import Sale, SaleItem
from inventory.models import Product, StockMovement
from django.db import models
from django.conf import settings

@login_required
def pos(request):
    products = Product.objects.filter(is_active=True, quantity__gt=0).order_by('name')
    context = {'products': products}
    return render(request, 'sales/pos.html', context)

@login_required
@transaction.atomic
def create_sale(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # Create sale
            sale = Sale(
                cashier=request.user,
                customer_name=data.get('customer_name', ''),
                subtotal=float(data['subtotal']),
                discount_total=float(data.get('discount_total', 0)),
                tax_total=float(data.get('tax_total', 0)),
                total=float(data['total']),
                paid=float(data['paid']),
                change=float(data.get('change', 0)),
                payment_method=data.get('payment_method', 'cash'),
                status='completed'
            )
            sale.save()
            
            # Create sale items and update inventory
            for item in data['items']:
                product = Product.objects.get(id=item['product_id'])
                
                # Create sale item
                sale_item = SaleItem(
                    sale=sale,
                    product=product,
                    quantity=int(item['quantity']),
                    unit_price=float(item['unit_price']),
                    discount_pct=float(item.get('discount_pct', 0)),
                    tax_pct=float(item.get('tax_pct', 0)),
                    line_total=float(item['line_total'])
                )
                sale_item.save()
                
                # Update product quantity
                product.quantity -= int(item['quantity'])
                product.save()
                
                # Create stock movement
                StockMovement.objects.create(
                    product=product,
                    type='sale',
                    quantity=int(item['quantity']),
                    unit_price=float(item['unit_price']),
                    reference=f"Sale #{sale.number}",
                )
            
            return JsonResponse({
                'success': True,
                'sale_id': sale.id,
                'sale_number': sale.number,
                'print_url': f'/sales/{sale.id}/receipt/?print'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def sale_list(request):
    sales = Sale.objects.all().order_by('-created_at')
    
    # Filter by date range if provided
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    if start_date:
        sales = sales.filter(created_at__date__gte=start_date)
    if end_date:
        sales = sales.filter(created_at__date__lte=end_date)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(sales, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'sales': page_obj,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'sales/sale_list.html', context)

@login_required
def sale_detail(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    context = {'sale': sale}
    return render(request, 'sales/sale_detail.html', context)

@login_required
def sale_receipt(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    
    # HTML receipt for printing
    if 'print' in request.GET:
        context = {'sale': sale}
        return render(request, 'sales/receipt_print.html', context)
    
    # PDF receipt for download
    if 'pdf' in request.GET:
        html_string = render_to_string('sales/receipt_pdf.html', {'sale': sale})
        html = HTML(string=html_string)
        result = html.write_pdf()
        
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="receipt_{sale.number}.pdf"'
        response['Content-Transfer-Encoding'] = 'binary'
        
        with tempfile.NamedTemporaryFile(delete=True) as output:
            output.write(result)
            output.flush()
            output = open(output.name, 'rb')
            response.write(output.read())
        
        return response
    
    context = {'sale': sale}
    return render(request, 'sales/sale_detail.html', context)

@login_required
def process_refund(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Create refund sale
                refund = Sale(
                    cashier=request.user,
                    customer_name=sale.customer_name,
                    subtotal=sale.subtotal,
                    discount_total=sale.discount_total,
                    tax_total=sale.tax_total,
                    total=sale.total,
                    paid=0,
                    change=0,
                    payment_method=sale.payment_method,
                    status='refunded',
                    refunded_from=sale
                )
                refund.save()
                
                # Create refund items and update inventory
                for item in sale.items.all():
                    # Create refund item
                    refund_item = SaleItem(
                        sale=refund,
                        product=item.product,
                        quantity=item.quantity,
                        unit_price=item.unit_price,
                        discount_pct=item.discount_pct,
                        tax_pct=item.tax_pct,
                        line_total=item.line_total
                    )
                    refund_item.save()
                    
                    # Update product quantity
                    item.product.quantity += item.quantity
                    item.product.save()
                    
                    # Create stock movement for refund
                    StockMovement.objects.create(
                        product=item.product,
                        type='return',
                        quantity=item.quantity,
                        unit_price=item.unit_price,
                        reference=f"Refund #{refund.number} for Sale #{sale.number}",
                        performed_by=request.user
                    )
                
                # Update original sale status
                sale.status = 'refunded'
                sale.save()
                
                messages.success(request, f'Refund processed successfully for Sale #{sale.number}.')
                return redirect('sale_detail', pk=refund.pk)
                
        except Exception as e:
            messages.error(request, f'Error processing refund: {str(e)}')
            return redirect('sale_detail', pk=sale.pk)
    
    context = {'sale': sale}
    return render(request, 'sales/process_refund.html', context)