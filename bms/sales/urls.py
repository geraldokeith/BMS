from django.urls import path
from . import views

urlpatterns = [
    path('pos/', views.pos, name='pos'),
    path('create-sale/', views.create_sale, name='create_sale'),
    path('sales/', views.sale_list, name='sale_list'),
    path('sales/<int:pk>/', views.sale_detail, name='sale_detail'),
    path('sales/<int:pk>/receipt/', views.sale_receipt, name='sale_receipt'),
    path('sales/<int:pk>/refund/', views.process_refund, name='process_refund'),
]