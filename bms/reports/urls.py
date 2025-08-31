from django.urls import path
from . import views

urlpatterns = [
    path('', views.reports_dashboard, name='reports_dashboard'),
    path('sales/', views.sales_report, name='sales_report'),
    path('inventory/', views.inventory_report, name='inventory_report'),
    path('product-performance/', views.product_performance, name='product_performance'),
    path('export-sales/', views.export_sales_report, name='export_sales_report'),
]