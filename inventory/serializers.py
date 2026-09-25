from rest_framework import serializers
from .models import InventoryProduct

# =======================================================
#              INVENTORY PRODUCT SERIALIZER
# =======================================================


class InventoryProductSerializer(serializers.ModelSerializer):

    available_quantity = serializers.ReadOnlyField()

    product_name = serializers.CharField(source="product.name", read_only=True)

    category_name = serializers.CharField(
        source="category.category_name", read_only=True
    )

    supplier_name = serializers.CharField(source="supplier.name", read_only=True)

    class Meta:
        model = InventoryProduct

        fields = [
            "id",
            "company",
            "product",
            "product_name",
            "category",
            "category_name",
            "supplier",
            "supplier_name",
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
            "product_name",
            "category_name",
            "supplier_name",
            "available_quantity",
            "created_at",
            "updated_at",
        ]


# =======================================================
#              INVENTORY PRODUCT LIST SERIALIZER
# =======================================================


class InventoryProductListSerializer(serializers.ModelSerializer):

    available_quantity = serializers.ReadOnlyField()

    product_name = serializers.CharField(source="product.name", read_only=True)

    category_name = serializers.CharField(
        source="category.category_name", read_only=True
    )

    supplier_name = serializers.CharField(source="supplier.name", read_only=True)

    class Meta:
        model = InventoryProduct

        fields = [
            "id",
            "product",
            "product_name",
            "category",
            "category_name",
            "supplier",
            "supplier_name",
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
            "product_name",
            "category_name",
            "supplier_name",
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

    # ===================================================
    #        RESERVED QUANTITY VALIDATION
    # ===================================================

    def validate_reserved_quantity(self, value):

        stock_quantity = self.initial_data.get("stock_quantity")

        if stock_quantity is None and self.instance:
            stock_quantity = self.instance.stock_quantity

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

    # ===================================================
    #        PRODUCT / COMPANY VALIDATION
    # ===================================================

    def validate_product(self, value):

        request = self.context.get("request")

        if request and hasattr(request.user, "company"):
            if value.company_id != request.user.company_id:
                raise serializers.ValidationError(
                    "The selected product does not belong to your company."
                )

        return value

    # ===================================================
    #        CATEGORY / COMPANY VALIDATION
    # ===================================================

    def validate_category(self, value):

        request = self.context.get("request")

        if request and hasattr(request.user, "company"):
            if value.company_id != request.user.company_id:
                raise serializers.ValidationError(
                    "The selected category does not belong to your company."
                )

        return value

    # ===================================================
    #        SKU VALIDATION
    # ===================================================

    def validate_sku(self, value):

        request = self.context.get("request")

        if not request:
            return value

        company = request.user

        queryset = InventoryProduct.objects.filter(company=company, sku__iexact=value)

        # During update, exclude current object
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                "An inventory product with this SKU already exists."
            )

        return value

    # ===================================================
    #        STOCK / RESERVED QUANTITY VALIDATION
    # ===================================================

    def validate(self, attrs):

        stock_quantity = attrs.get(
            "stock_quantity", self.instance.stock_quantity if self.instance else 0
        )

        reserved_quantity = attrs.get(
            "reserved_quantity", self.instance.reserved_quantity if self.instance else 0
        )

        if reserved_quantity > stock_quantity:
            raise serializers.ValidationError(
                {
                    "reserved_quantity": (
                        "Reserved quantity cannot be greater than " "stock quantity."
                    )
                }
            )

        return attrs
