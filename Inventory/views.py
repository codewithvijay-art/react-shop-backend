
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from .models import Product, Order, Payment, CartPayment, CartPaymentItem

import razorpay
from django.conf import settings
from rest_framework.exceptions import APIException


from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes
)
from rest_framework.response import Response
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from .models import Product, Order
from .serializers import ProductSerializer, OrderSerializer
from .forms import RegisterForm


# ADMIN OR READ-ONLY PERMISSION
class IsAdminOrReadOnly(IsAdminUser):

    def has_permission(self, request, view):

        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True

        return super().has_permission(request, view)


# CUSTOMER REGISTRATION
def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Registration Successful!")
            return redirect('login')
        else:
            messages.error(
                request,
                "Registration failed! Please check the errors."
            )
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


# CUSTOMER LOGIN
def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            messages.success(request, "Login Successful!")
            return redirect('product_list')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm(request)

    return render(request, 'accounts/login.html', {'form': form})


# CUSTOMER LOGOUT
def user_logout(request):
    auth_logout(request)
    messages.success(request, "Logout Successful!")
    return redirect('login')


# GET AND POST PRODUCT API
@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAdminOrReadOnly])
def product_api(request):

    # GET ALL PRODUCTS - PUBLIC
    if request.method == 'GET':
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

    # CREATE NEW PRODUCT - ADMIN ONLY
    elif request.method == 'POST':
        print("UPLOADED FILES:", request.FILES)
        serializer = ProductSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)


# GET, PUT AND PATCH SINGLE PRODUCT API
@api_view(['GET', 'PUT', 'PATCH'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAdminOrReadOnly])
def update_product_api(request, id):

    product = get_object_or_404(Product, id=id)

    # GET ONE PRODUCT - PUBLIC
    if request.method == 'GET':
        serializer = ProductSerializer(product)
        return Response(serializer.data)

    # PUT - UPDATE ALL FIELDS - ADMIN ONLY
    elif request.method == 'PUT':
        serializer = ProductSerializer(
            product,
            data=request.data
        )

    # PATCH - UPDATE SELECTED FIELDS - ADMIN ONLY
    elif request.method == 'PATCH':
        serializer = ProductSerializer(
            product,
            data=request.data,
            partial=True
        )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

    return Response(serializer.errors, status=400)


# DELETE PRODUCT API - ADMIN ONLY
@api_view(['DELETE'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAdminOrReadOnly])
def delete_product_api(request, id):

    product = get_object_or_404(Product, id=id)

    product.delete()

    return Response(
        {"message": "Product deleted successfully!"},
        status=200
    )


# PRODUCT LIST PAGE
def product_list(request):
    products = Product.objects.all()

    return render(
        request,
        'Inventory/product_list.html',
        {'products': products}
    )


# CUSTOMER PURCHASE API
@api_view(['POST'])
def purchase_product_api(request, id):

    quantity = request.data.get('quantity')

    # CHECK QUANTITY
    if (
        isinstance(quantity, bool)
        or not isinstance(quantity, int)
        or quantity <= 0
    ):
        return Response(
            {"error": "Enter a valid quantity."},
            status=400
        )

    # CHECK AND UPDATE STOCK SAFELY
    with transaction.atomic():

        product = get_object_or_404(
            Product.objects.select_for_update(),
            id=id
        )

        if product.stock < quantity:
            return Response(
                {"error": "Insufficient stock!"},
                status=400
            )

        product.stock -= quantity

        product.save(update_fields=['stock'])

    serializer = ProductSerializer(product)

    return Response({
        "message": "Purchase successful!",
        "product": serializer.data
    }, status=200)


# CUSTOMER CHECKOUT API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def checkout_api(request):

        product_id = request.data.get('product')
        quantity = request.data.get('quantity')

        # CUSTOMER DELIVERY DETAILS
        customer_name = request.data.get('customer_name', '').strip()
        phone_number = request.data.get('phone_number', '').strip()
        delivery_address = request.data.get('delivery_address', '').strip()
        print("CHECKOUT DETAILS:", customer_name, phone_number, delivery_address)

        # VALIDATE PRODUCT ID
        if (
                isinstance(product_id, bool)
                or not isinstance(product_id, int)
        ):
            return Response(
                {"error": "Invalid product ID."},
                status=400
            )

        # VALIDATE QUANTITY
        if (
                isinstance(quantity, bool)
                or not isinstance(quantity, int)
                or quantity <= 0
        ):
            return Response(
                {"error": "Enter a valid quantity."},
                status=400
            )

        # VALIDATE CUSTOMER DETAILS
        if not customer_name:
            return Response(
                {"error": "Please enter your name."},
                status=400
            )

        if not phone_number.isdigit() or len(phone_number) != 10:
            return Response(
                {"error": "Enter a valid 10-digit phone number."},
                status=400
            )

        if not delivery_address:
            return Response(
                {"error": "Please enter your delivery address."},
                status=400
            )

        # CHECK STOCK AND CREATE ORDER
        with transaction.atomic():

            product = get_object_or_404(
                Product.objects.select_for_update(),
                id=product_id
            )

            if product.stock < quantity:
                return Response(
                    {"error": "Insufficient stock!"},
                    status=400
                )

            total_price = product.price * quantity

            order = Order.objects.create(
                user=request.user,
                product=product,
                quantity=quantity,
                total_price=total_price,
                customer_name=customer_name,
                phone_number=phone_number,
                delivery_address=delivery_address,
                status='Confirmed'
            )

            product.stock -= quantity
            product.save(update_fields=['stock'])

        serializer = OrderSerializer(order)

        return Response({
            "message": "Order placed successfully!",
            "order": serializer.data
        }, status=201)


# CUSTOMER ORDER HISTORY API
@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def my_orders_api(request):

    # Get orders belonging to the logged-in customer
    orders = Order.objects.filter(
        user=request.user
    ).select_related(
        'product'
    ).order_by('-created_at')

    # Convert orders into JSON
    serializer = OrderSerializer(
        orders,
        many=True
    )

    return Response(serializer.data)
@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_orders_api(request):

    orders = Order.objects.select_related(
        'user',
        'product'
    ).order_by('-created_at')

    serializer = OrderSerializer(
        orders,
        many=True
    )

    return Response(serializer.data)

# CUSTOMER LOGIN API
@api_view(['POST'])
def customer_login_api(request):

    email = request.data.get('email')
    password = request.data.get('password')

    if not email or not password:
        return Response(
            {"error": "Email and password are required."},
            status=400
        )

    try:
        user = User.objects.get(email__iexact=email)

    except User.DoesNotExist:
        return Response(
            {"error": "Invalid email or password."},
            status=400
        )

    except User.MultipleObjectsReturned:
        return Response(
            {"error": "Multiple accounts use this email."},
            status=400
        )

    authenticated_user = authenticate(
        request,
        username=user.username,
        password=password
    )

    if authenticated_user is None:
        return Response(
            {"error": "Invalid email or password."},
            status=400
        )

    token, created = Token.objects.get_or_create(
        user=authenticated_user
    )

    return Response({
        "message": "Login successful!",
        "token": token.key,
        "username": authenticated_user.username,
        "email": authenticated_user.email,
        "is_staff": authenticated_user.is_staff
    })


# CUSTOMER PROFILE API
@api_view(['PATCH'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def customer_profile_api(request):

    user = request.user

    username = request.data.get('username', user.username)
    email = request.data.get('email', user.email)

    username = username.strip()
    email = email.strip()

    if not username or not email:
        return Response(
            {"error": "Username and email are required."},
            status=400
        )

    if User.objects.filter(
        username__iexact=username
    ).exclude(pk=user.pk).exists():
        return Response(
            {"error": "This username is already taken."},
            status=400
        )

    if User.objects.filter(
        email__iexact=email
    ).exclude(pk=user.pk).exists():
        return Response(
            {"error": "This email is already registered."},
            status=400
        )

    user.username = username
    user.email = email
    user.save()

    return Response({
        "message": "Profile updated successfully!",
        "username": user.username,
        "email": user.email
    })


# CUSTOMER REGISTRATION API
@api_view(['POST'])
def customer_register_api(request):

    username = request.data.get('username', '').strip()
    email = request.data.get('email', '').strip()
    password = request.data.get('password', '')
    password2 = request.data.get('password2', '')

    if not username or not email or not password or not password2:
        return Response(
            {"error": "All fields are required."},
            status=400
        )

    if password != password2:
        return Response(
            {"error": "Passwords do not match."},
            status=400
        )

    if User.objects.filter(username__iexact=username).exists():
        return Response(
            {"error": "Username already exists."},
            status=400
        )

    if User.objects.filter(email__iexact=email).exists():
        return Response(
            {"error": "Email already registered."},
            status=400
        )

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password
    )

    return Response({
        "message": "Registration successful!",
        "username": user.username,
        "email": user.email
    }, status=201)


# RAZORPAY CREATE PAYMENT ORDER API

@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def create_razorpay_order(request):

    items = request.data.get('items')

    customer_name = request.data.get('customer_name', '').strip()
    phone_number = request.data.get('phone_number', '').strip()
    delivery_address = request.data.get('delivery_address', '').strip()

    if not isinstance(items, list) or not items:
        return Response({"error": "Your cart is empty."}, status=400)

    if not customer_name:
        return Response({"error": "Customer name is required."}, status=400)

    if not phone_number.isdigit() or len(phone_number) != 10:
        return Response({"error": "Enter a valid 10-digit phone number."}, status=400)

    if not delivery_address:
        return Response({"error": "Delivery address is required."}, status=400)

    product_ids = []
    quantities = {}

    for item in items:

        if not isinstance(item, dict):
            return Response({"error": "Invalid cart item."}, status=400)

        product_id = item.get('product_id')
        quantity = item.get('quantity')

        if not isinstance(product_id, int) or isinstance(product_id, bool):
            return Response({"error": "Invalid product ID."}, status=400)

        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
            return Response({"error": "Invalid product quantity."}, status=400)

        if product_id in quantities:
            return Response({"error": "Duplicate products are not allowed."}, status=400)

        product_ids.append(product_id)
        quantities[product_id] = quantity

    products = Product.objects.in_bulk(product_ids)

    if len(products) != len(product_ids):
        return Response({"error": "One or more products were not found."}, status=404)

    total_price = 0

    for product_id, quantity in quantities.items():

        product = products[product_id]

        if product.stock < quantity:
            return Response(
                {"error": f"Insufficient stock for {product.name}."},
                status=400
            )

        total_price += product.price * quantity
        amount_paise = int(total_price * 100)

    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )

    try:
        razorpay_order = client.order.create({
            "amount": amount_paise,
            "currency": "INR"
        })

    except Exception as e:
        print("RAZORPAY ORDER ERROR:", repr(e))

        return Response(
            {"error": "Unable to create Razorpay order. Please try again."},
            status=502
        )

    payment = CartPayment.objects.create(
        user=request.user,
        razorpay_order_id=razorpay_order['id'],
        amount=amount_paise,
        customer_name=customer_name,
        phone_number=phone_number,
        delivery_address=delivery_address,
        status='Pending'
    )

    for product_id, quantity in quantities.items():

        product = products[product_id]

        CartPaymentItem.objects.create(
            payment=payment,
            product=product,
            quantity=quantity,
            unit_price=product.price
        )

    return Response({
        "message": "Cart payment order created.",
        "payment_record_id": payment.id,
        "razorpay_order_id": razorpay_order['id'],
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
        "amount": razorpay_order['amount'],
        "currency": "INR"
    }, status=201)


# RAZORPAY PAYMENT VERIFICATION API

@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def verify_razorpay_payment(request):


    razorpay_order_id = request.data.get('razorpay_order_id')
    razorpay_payment_id = request.data.get('razorpay_payment_id')
    razorpay_signature = request.data.get('razorpay_signature')

    if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
        return Response(
            {"error": "Payment details are missing."},
            status=400
        )

    payment = get_object_or_404(
        CartPayment,
        razorpay_order_id=razorpay_order_id,
        user=request.user
    )

    if payment.status != 'Pending':
        return Response(
            {"error": "This payment has already been processed."},
            status=409
        )

    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )

    try:
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        })

        razorpay_payment = client.payment.fetch(razorpay_payment_id)

    except Exception:
        return Response(
            {"error": "Payment verification failed."},
            status=400
        )

    if (
        razorpay_payment.get('order_id') != payment.razorpay_order_id
        or razorpay_payment.get('amount') != payment.amount
        or razorpay_payment.get('currency') != 'INR'
        or razorpay_payment.get('status') != 'captured'
    ):
        return Response(
            {"error": "Payment is not successfully captured."},
            status=400
        )

    try:
        with transaction.atomic():

            payment = CartPayment.objects.select_for_update().get(
                id=payment.id
            )

            if payment.status != 'Pending':
                return Response(
                    {"error": "This payment has already been processed."},
                    status=409
                )

            if CartPayment.objects.filter(
                razorpay_payment_id=razorpay_payment_id
            ).exclude(id=payment.id).exists():
                return Response(
                    {"error": "This payment ID has already been used."},
                    status=400
                )

            payment_items = list(
                payment.items.select_related('product')
            )

            if not payment_items:
                return Response(
                    {"error": "No products found in this payment."},
                    status=400
                )

            product_ids = [
                item.product_id for item in payment_items
            ]

            locked_products = {
                product.id: product
                for product in Product.objects.select_for_update().filter(
                    id__in=product_ids
                )
            }

            # Check stock for every product before creating orders.
            for item in payment_items:
                product = locked_products.get(item.product_id)

                if product is None or product.stock < item.quantity:
                    return Response(
                        {"error": "Insufficient stock for one or more products."},
                        status=400
                    )

            orders = []

            for item in payment_items:

                product = locked_products[item.product_id]

                total_price = item.unit_price * item.quantity

                order = Order.objects.create(
                    user=payment.user,
                    product=product,
                    quantity=item.quantity,
                    total_price=total_price,
                    customer_name=payment.customer_name,
                    phone_number=payment.phone_number,
                    delivery_address=payment.delivery_address,
                    status='Confirmed'
                )

                product.stock -= item.quantity
                product.save(update_fields=['stock'])

                orders.append(order)

            payment.razorpay_payment_id = razorpay_payment_id
            payment.status = 'Paid'

            payment.save(update_fields=[
                'razorpay_payment_id',
                'status'
            ])

    except Exception:
        return Response(
            {
                "error": "Unable to confirm the order. Please contact support."
            },
            status=500
        )

    serializer = OrderSerializer(orders, many=True)

    return Response({
        "message": "Payment successful! All orders confirmed.",
        "orders": serializer.data
    }, status=201)