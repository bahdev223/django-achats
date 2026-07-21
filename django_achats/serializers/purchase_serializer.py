from rest_framework import serializers
from django_achats.models import Purchase, PurchaseItem


class PurchaseItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseItem
        fields = [
            "id", "product_id", "product_name", "quantity", "unit_price",
            "tax_rate", "discount_pct", "subtotal", "tax_amount",
            "discount_amount", "total",
        ]
        read_only_fields = ["id", "subtotal", "tax_amount", "discount_amount", "total"]


class PurchaseListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Purchase
        fields = [
            "id", "number", "supplier_name", "status", "grand_total",
            "currency", "version", "created_at", "confirmed_at",
        ]


class PurchaseDetailSerializer(serializers.ModelSerializer):
    items = PurchaseItemSerializer(many=True, read_only=True)

    class Meta:
        model = Purchase
        fields = [
            "id", "number", "supplier_id", "supplier_name", "status",
            "subtotal", "tax_total", "discount_total", "grand_total",
            "currency", "notes", "version", "items",
            "created_by", "created_at", "updated_at",
            "confirmed_at", "received_at", "cancelled_at",
        ]


class PurchaseCreateSerializer(serializers.Serializer):
    supplier_id = serializers.IntegerField(required=False, allow_null=True)
    supplier_name = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class PurchaseAddItemSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    product_name = serializers.CharField(max_length=255)
    quantity = serializers.IntegerField(min_value=1)
    unit_price = serializers.DecimalField(max_digits=18, decimal_places=2)
    tax_rate = serializers.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount_pct = serializers.DecimalField(max_digits=5, decimal_places=2, default=0)
