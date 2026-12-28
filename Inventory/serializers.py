
from rest_framework import serializers
from .models import Product, Order


class ProductSerializer(serializers.ModelSerializer):

    image = serializers.SerializerMethodField()

    def get_image(self, obj):

        cloudinary_images = {
            1: "https://res.cloudinary.com/l3qb6p5i/image/upload/v1798356275/apple.jpg",
            2: "https://res.cloudinary.com/l3qb6p5i/image/upload/v1798357900/vivo.jpg",
            4: "https://res.cloudinary.com/l3qb6p5i/image/upload/v1798356902/redmi.jpg",
            8: "https://res.cloudinary.com/l3qb6p5i/image/upload/v1798356873/nokia.jpg",
            10: "https://res.cloudinary.com/l3qb6p5i/image/upload/v1798357933/nothing.jpg",
            11: "https://res.cloudinary.com/l3qb6p5i/image/upload/v1798356888/41Aa2smwv-L.jpg",
            12: "https://res.cloudinary.com/l3qb6p5i/image/upload/v1798434841/smartwatch.jpg",
            30003: "https://res.cloudinary.com/l3qb6p5i/image/upload/v1798434841/smartwatch.jpg",

        }

        return cloudinary_images.get(obj.id)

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
