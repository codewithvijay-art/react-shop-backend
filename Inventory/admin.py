
from django.contrib import admin
from .models import Product, Order, Payment, CartPayment, CartPaymentItem


class CartPaymentItemInline(admin.TabularInline):
    model = CartPaymentItem
    extra = 0


class CartPaymentAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'amount_in_rupees',
        'status',
        'razorpay_order_id',
        'created_at'
    )

    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'razorpay_order_id')
    inlines = [CartPaymentItemInline]

    exclude = ('amount',)
    readonly_fields = ('amount_in_rupees',)

    @admin.display(description='Amount')
    def amount_in_rupees(self, obj):
        return f"₹{obj.amount / 100:.2f}"


class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'price', 'stock')


class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'product',
        'quantity',
        'total_price',
        'status',
        'created_at'
    )
    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'product__name')


class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'amount',
        'status',
        'razorpay_order_id',
        'created_at'
    )


admin.site.register(Product, ProductAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(Payment, PaymentAdmin)
admin.site.register(CartPayment, CartPaymentAdmin)
