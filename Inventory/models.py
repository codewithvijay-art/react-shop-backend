
from django.db import models
from django.contrib.auth.models import User


class Product(models.Model):
    name = models.CharField(max_length=100)
    price = models.IntegerField()
    description = models.TextField()
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    stock = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name


class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    quantity = models.PositiveIntegerField(default=1)
    total_price = models.IntegerField()

    customer_name = models.CharField(max_length=150, default="")
    phone_number = models.CharField(max_length=15, default="")
    delivery_address = models.TextField(default="")

    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='Pending')

    def __str__(self):
        return f"Order {self.id} - {self.product.name if self.product else 'Deleted product'}"


class Payment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    quantity = models.PositiveIntegerField(default=1)

    razorpay_order_id = models.CharField(max_length=100, unique=True)

    razorpay_payment_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        unique=True
    )

    amount = models.PositiveIntegerField()
    status = models.CharField(max_length=20, default='Pending')

    customer_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=15)
    delivery_address = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment {self.id} - {self.status}"


# ONE PAYMENT FOR THE ENTIRE CART

class CartPayment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    razorpay_order_id = models.CharField(max_length=100, unique=True)

    razorpay_payment_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        unique=True
    )

    amount = models.PositiveIntegerField()
    status = models.CharField(max_length=20, default='Pending')

    customer_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=15)
    delivery_address = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Cart Payment {self.id} - {self.status}"


class CartPaymentItem(models.Model):
    payment = models.ForeignKey(
        CartPayment,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT
    )

    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
