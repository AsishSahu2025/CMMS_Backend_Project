from rest_framework import serializers
from .models import InventoryProduct

# =======================================================
#              INVENTORY PRODUCT SERIALIZER
# =======================================================


class InventoryProductSerializer(serializers.ModelSerializer):

    available_quantity = serializers.ReadOnlyField()

    class Meta:
        model = InventoryProduct
        fields = [
            "id",
            "company",
            "product",
            "category",
            "supplier",
            "name",
            "sku",
            "description",
            "price",
            "cost_price",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "status",
            "image",
            "qr_code",
            "expire_date",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "company",
            "available_quantity",
            "created_at",
            "updated_at",
        ]


# =======================================================
#              INVENTORY PRODUCT LIST SERIALIZER
# =======================================================


class InventoryProductListSerializer(serializers.ModelSerializer):

    available_quantity = serializers.ReadOnlyField()

    class Meta:
        model = InventoryProduct
        fields = [
            "id",
            "product",
            "category",
            "supplier",
            "name",
            "sku",
            "price",
            "cost_price",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "status",
            "image",
            "expire_date",
            "is_active",
        ]

        read_only_fields = [
            "id",
            "available_quantity",
        ]


# =======================================================
#          INVENTORY PRODUCT CREATE / UPDATE
# =======================================================


class InventoryProductCreateUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = InventoryProduct
        fields = [
            "product",
            "category",
            "supplier",
            "name",
            "sku",
            "description",
            "price",
            "cost_price",
            "stock_quantity",
            "reserved_quantity",
            "status",
            "image",
            "qr_code",
            "expire_date",
            "is_active",
        ]

    def validate_reserved_quantity(self, value):
        stock_quantity = self.initial_data.get("stock_quantity")

        if stock_quantity is not None:
            try:
                stock_quantity = int(stock_quantity)
            except (ValueError, TypeError):
                raise serializers.ValidationError(
                    "Stock quantity must be a valid number."
                )

            if value > stock_quantity:
                raise serializers.ValidationError(
                    "Reserved quantity cannot be greater than stock quantity."
                )

        return value
