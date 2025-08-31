from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from .models import Product, Category, Supplier, StockMovement
from .forms import ProductForm, CategoryForm, SupplierForm, StockAdjustmentForm
import csv
from django.http import HttpResponse

def is_admin(user):
    return user.is_staff or user.is_superuser

@login_required
def product_list(request):
    query = request.GET.get('q', '')
    category_id = request.GET.get('category', '')
    
    products = Product.objects.filter(is_active=True)
    
    if query:
        products = products.filter(
            Q(name__icontains=query) | 
            Q(sku__icontains=query) |
            Q(description__icontains=query)
        )
    
    if category_id:
        products = products.filter(category_id=category_id)
    
    # Pagination
    paginator = Paginator(products, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    categories = Category.objects.all()
    
    context = {
        'products': page_obj,
        'categories': categories,
        'query': query,
        'selected_category': category_id,
    }
    
    return render(request, 'inventory/product_list.html', context)

@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    movements = StockMovement.objects.filter(product=product).order_by('-created_at')[:10]
    
    context = {
        'product': product,
        'movements': movements,
    }
    
    return render(request, 'inventory/product_detail.html', context)

@login_required
@user_passes_test(is_admin)
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" created successfully.')
            return redirect('product_list')
    else:
        form = ProductForm()
    
    context = {'form': form}
    return render(request, 'inventory/product_form.html', context)

@login_required
@user_passes_test(is_admin)
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" updated successfully.')
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    
    context = {'form': form, 'product': product}
    return render(request, 'inventory/product_form.html', context)

@login_required
@user_passes_test(is_admin)
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        product.is_active = False
        product.save()
        messages.success(request, f'Product "{product.name}" deleted successfully.')
        return redirect('product_list')
    
    context = {'product': product}
    return render(request, 'inventory/product_confirm_delete.html', context)

@login_required
@user_passes_test(is_admin)
def stock_adjustment(request, pk):
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        form = StockAdjustmentForm(request.POST)
        if form.is_valid():
            adjustment = form.save(commit=False)
            adjustment.product = product
            adjustment.performed_by = request.user
            adjustment.type = 'adjustment'
            
            # Update product quantity
            if adjustment.quantity > 0:
                product.quantity += adjustment.quantity
                product.save()
                
                adjustment.save()
                messages.success(request, f'Stock increased by {adjustment.quantity} for "{product.name}".')
            else:
                messages.error(request, 'Adjustment quantity must be greater than 0.')
            
            return redirect('product_detail', pk=product.pk)
    else:
        form = StockAdjustmentForm()
    
    context = {'form': form, 'product': product}
    return render(request, 'inventory/stock_adjustment.html', context)

@login_required
@user_passes_test(is_admin)
def import_products(request):
    if request.method == 'POST' and request.FILES['csv_file']:
        csv_file = request.FILES['csv_file']
        
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'Please upload a CSV file.')
            return redirect('product_list')
        
        decoded_file = csv_file.read().decode('utf-8').splitlines()
        reader = csv.DictReader(decoded_file)
        
        imported = 0
        errors = []
        
        for row_num, row in enumerate(reader, start=2):  # Start at 2 to account for header
            try:
                # Create or update product
                product, created = Product.objects.get_or_create(
                    sku=row['sku'],
                    defaults={
                        'name': row['name'],
                        'cost_price': row['cost_price'],
                        'selling_price': row['selling_price'],
                        'quantity': row.get('quantity', 0),
                        'reorder_level': row.get('reorder_level', 5),
                    }
                )
                
                if not created:
                    product.name = row['name']
                    product.cost_price = row['cost_price']
                    product.selling_price = row['selling_price']
                    product.quantity = row.get('quantity', product.quantity)
                    product.reorder_level = row.get('reorder_level', product.reorder_level)
                    product.save()
                
                imported += 1
                
            except Exception as e:
                errors.append(f"Row {row_num}: {str(e)}")
        
        if imported > 0:
            messages.success(request, f'Successfully imported {imported} products.')
        
        if errors:
            messages.warning(request, f'Some errors occurred: {", ".join(errors[:5])}')
        
        return redirect('product_list')
    
    return render(request, 'inventory/import_products.html')

@login_required
@user_passes_test(is_admin)
def export_products(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="products.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['sku', 'name', 'category', 'cost_price', 'selling_price', 'quantity', 'reorder_level'])
    
    products = Product.objects.filter(is_active=True)
    for product in products:
        writer.writerow([
            product.sku,
            product.name,
            product.category.name if product.category else '',
            product.cost_price,
            product.selling_price,
            product.quantity,
            product.reorder_level
        ])
    
    return response

@login_required
def category_list(request):
    categories = Category.objects.all()
    context = {'categories': categories}
    return render(request, 'inventory/category_list.html', context)

@login_required
@user_passes_test(is_admin)
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Category "{category.name}" created successfully.')
            return redirect('category_list')
    else:
        form = CategoryForm()
    
    context = {'form': form}
    return render(request, 'inventory/category_form.html', context)

@login_required
@user_passes_test(is_admin)
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Category "{category.name}" updated successfully.')
            return redirect('category_list')
    else:
        form = CategoryForm(instance=category)
    
    context = {'form': form, 'category': category}
    return render(request, 'inventory/category_form.html', context)

@login_required
@user_passes_test(is_admin)
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        # Check if category is used by any products
        if category.product_set.exists():
            messages.error(request, f'Cannot delete category "{category.name}" because it is used by products.')
            return redirect('category_list')
        
        category.delete()
        messages.success(request, f'Category "{category.name}" deleted successfully.')
        return redirect('category_list')
    
    context = {'category': category}
    return render(request, 'inventory/category_confirm_delete.html', context)

@login_required
def supplier_list(request):
    suppliers = Supplier.objects.all()
    context = {'suppliers': suppliers}
    return render(request, 'inventory/supplier_list.html', context)

@login_required
@user_passes_test(is_admin)
def supplier_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f'Supplier "{supplier.name}" created successfully.')
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    
    context = {'form': form}
    return render(request, 'inventory/supplier_form.html', context)

@login_required
@user_passes_test(is_admin)
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f'Supplier "{supplier.name}" updated successfully.')
            return redirect('supplier_list')
    else:
        form = SupplierForm(instance=supplier)
    
    context = {'form': form, 'supplier': supplier}
    return render(request, 'inventory/supplier_form.html', context)

@login_required
@user_passes_test(is_admin)
def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    
    if request.method == 'POST':
        # Check if supplier is used by any products
        if supplier.product_set.exists():
            messages.error(request, f'Cannot delete supplier "{supplier.name}" because it is used by products.')
            return redirect('supplier_list')
        
        supplier.delete()
        messages.success(request, f'Supplier "{supplier.name}" deleted successfully.')
        return redirect('supplier_list')
    
    context = {'supplier': supplier}
    return render(request, 'inventory/supplier_confirm_delete.html', context)