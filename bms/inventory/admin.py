from django.contrib import admin
from .models import Category, Supplier, Product, StockMovement

@admin.register(Category)
class Category(admin.ModelAdmin):
    list_display = [
        'name',
        'created_at',
    ]

@admin.register(Supplier)
class supplier(admin.ModelAdmin):
    list_display = [
        'name',
        'contact_person',
        'phone',
        'email',
        'address'
    ]

@admin.register(Product)
class product(admin.ModelAdmin):
    list_display = [
        'sku',
        'name',
        'category',

    ]

@admin.register(StockMovement)
class stockmovement(admin.ModelAdmin):
    list_display = [
        'product',
        'type',
        'reference',
    ]