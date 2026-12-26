
from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # PRODUCT APIs
    path('api/products/', views.product_api, name='product_api'),
    path('api/products/<int:id>/', views.update_product_api, name='update_product_api'),
    path('api/products/<int:id>/delete/', views.delete_product_api, name='delete_product_api'),
    path('api/products/<int:id>/purchase/', views.purchase_product_api, name='purchase_product_api'),

    # CUSTOMER CHECKOUT API
    path('api/checkout/', views.checkout_api, name='checkout'),
    path('api/my-orders/', views.my_orders_api, name='my_orders_api'),
    path('api/admin-orders/', views.admin_orders_api, name='admin_orders_api'),
    path('api/login/', views.customer_login_api, name='customer_login_api'),
    path('api/profile/', views.customer_profile_api, name='customer_profile_api'),
    path('api/register/', views.customer_register_api, name='customer_register_api'),
    
    path('api/create-payment/', views.create_razorpay_order, name='create_razorpay_order'),
    path('api/verify-payment/', views.verify_razorpay_payment, name='verify_razorpay_payment'),
]
