from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    # Product price API
    path('api/product-price/', views.product_price_api, name='product_price_api'),

    # Sales Orders
    path('orders/', views.order_list, name='order_list'),
    path('quotations/', views.quotation_list, name='quotation_list'),
    path('orders/create/', views.order_create, name='order_create'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/edit/', views.order_edit, name='order_edit'),
    path('orders/<int:pk>/delete/', views.order_delete, name='order_delete'),
    path('orders/<int:pk>/confirm/', views.order_confirm, name='order_confirm'),
    path('orders/<int:pk>/invoice/', views.order_to_invoice, name='order_to_invoice'),
]
