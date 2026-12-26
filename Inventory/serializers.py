from rest_framework import serializers
from .models import Product, Order


class ProductSerializer(serializers.ModelSerializer):

    class Meta:
        model = Product
        fields = '__all__'


class OrderSerializer(serializers.ModelSerializer):

    customer_username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    product_name = serializers.SerializerMethodField()

    def get_product_name(self, obj):
        if obj.product:
            return obj.product.name
        return "Deleted Product"

    class Meta:
        model = Order
        fields = [
            'id',
            'user',
            'customer_username',
            'customer_name',
            'phone_number',
            'delivery_address',
            'product',
            'product_name',
            'quantity',
            'total_price',
            'created_at',
            'status'
        ]

        read_only_fields = [
            'id',
            'user',
            'total_price',
            'created_at',
            'status'
        ]