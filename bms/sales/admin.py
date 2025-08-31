from django.contrib import admin
from .models import Sale, SaleItem

@admin.register(Sale)
class Sale(admin.ModelAdmin):
    list_display = [
        'number'
    ]

@admin.register(SaleItem)
class SaleItem(admin.ModelAdmin):
    list_display = [
        'product'
    ]