from rest_framework import serializers

from .models import (
    Product,
    ProductCategory,
)

from .business_rules import LIFECYCLE_TRL_MAPPING

from warehouses.models import Warehouse

# =============================================================
#                 PRODUCT CREATE SERIALIZER
# =============================================================


class ProductCreateSerializer(serializers.ModelSerializer):

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Product
        fields = "__all__"

        read_only_fields = [
            "product_uid",
            "company",
            "status",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        # -----------------------------------------------------
        # Date Validation
        # -----------------------------------------------------

        start_date = attrs.get("start_date")
        target_date = attrs.get("target_date")

        if start_date and target_date and target_date < start_date:
            raise serializers.ValidationError(
                {
                    "message": (
                        "Target date must be greater than or equal "
                        "to the start date."
                    )
                }
            )

        # -----------------------------------------------------
        # Company
        # -----------------------------------------------------

        company = self.context["request"].user

        # -----------------------------------------------------
        # Product Category Validation
        # -----------------------------------------------------

        product_category = attrs.get("product_category")

        if product_category and product_category.company_id != company.id:
            raise serializers.ValidationError(
                {"product_category": ("Invalid product category.")}
            )

        # -----------------------------------------------------
        # Warehouse Validation
        # -----------------------------------------------------

        warehouse = attrs.get("warehouse")

        if warehouse and warehouse.company_id != company.id:
            raise serializers.ValidationError({"warehouse": ("Invalid warehouse.")})

        # -----------------------------------------------------
        # Lifecycle Stage Validation
        # -----------------------------------------------------

        lifecycle_stage = attrs.get("lifecycle_stage")
        current_trl = attrs.get("current_trl")

        allowed_trls = LIFECYCLE_TRL_MAPPING.get(lifecycle_stage)

        if allowed_trls is not None and current_trl not in allowed_trls:
            raise serializers.ValidationError(
                {
                    "current_trl": (
                        f"{current_trl} is not allowed for "
                        f"{lifecycle_stage.replace('_', ' ').title()} "
                        "stage."
                    )
                }
            )

        return attrs


# =============================================================
#                 PRODUCT UPDATE SERIALIZER
# =============================================================


class ProductUpdateSerializer(serializers.ModelSerializer):

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Product
        fields = "__all__"

        read_only_fields = [
            "product_uid",
            "company",
            "status",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        # -----------------------------------------------------
        # Date Validation
        # -----------------------------------------------------

        start_date = attrs.get(
            "start_date",
            self.instance.start_date,
        )

        target_date = attrs.get(
            "target_date",
            self.instance.target_date,
        )

        if start_date and target_date and target_date < start_date:
            raise serializers.ValidationError(
                {
                    "message": (
                        "Target date must be greater than or equal "
                        "to the start date."
                    )
                }
            )

        # -----------------------------------------------------
        # Company
        # -----------------------------------------------------

        company = self.context["request"].user

        # -----------------------------------------------------
        # Product Category Validation
        # -----------------------------------------------------

        product_category = attrs.get("product_category")

        if product_category and product_category.company_id != company.id:
            raise serializers.ValidationError(
                {"product_category": ("Invalid product category.")}
            )

        # -----------------------------------------------------
        # Warehouse Validation
        # -----------------------------------------------------

        warehouse = attrs.get(
            "warehouse",
            self.instance.warehouse,
        )

        if warehouse and warehouse.company_id != company.id:
            raise serializers.ValidationError({"warehouse": ("Invalid warehouse.")})

        lifecycle_stage = attrs.get(
            "lifecycle_stage",
            self.instance.lifecycle_stage,
        )

        current_trl = attrs.get(
            "current_trl",
            self.instance.current_trl,
        )

        allowed_trls = LIFECYCLE_TRL_MAPPING.get(lifecycle_stage)

        if allowed_trls is not None and current_trl not in allowed_trls:
            raise serializers.ValidationError(
                {
                    "current_trl": (
                        f"{current_trl} is not allowed for "
                        f"{lifecycle_stage.replace('_', ' ').title()} "
                        "stage."
                    )
                }
            )

        return attrs


# =============================================================
#                   PRODUCT LIST SERIALIZER
# =============================================================


from rest_framework import serializers
from .models import Product


class ProductListSerializer(serializers.ModelSerializer):

    product_category_name = serializers.CharField(
        source="product_category.category_name", read_only=True
    )

    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    company_name = serializers.CharField(source="company.company_name", read_only=True)

    class Meta:
        model = Product

        fields = [
            "id",
            "product_uid",
            "name",
            "product_category",
            "product_category_name",
            "warehouse",
            "warehouse_name",
            "company",
            "company_name",
            "description",
            "product_serial_num",
            "product_version",
            "bom_version",
            "lifecycle_stage",
            "current_trl",
            "target_trl",
            "project_name",
            "lead_engineer",
            "design_owner",
            "start_date",
            "target_date",
            "status",
            "product_status",
            "model_number",
            "part_number",
            "firmware_version",
            "hardware_version",
            "processor",
            "memory",
            "storage",
            "power_supply",
            "connectivity",
            "interfaces",
            "enclosure_type",
            "dimensions",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "product_uid",
            "product_category_name",
            "warehouse_name",
            "company_name",
            "created_at",
            "updated_at",
        ]


# =============================================================
#                  PRODUCT DETAIL SERIALIZER
# =============================================================


class ProductDetailSerializer(serializers.ModelSerializer):

    product_category_name = serializers.CharField(
        source="product_category.category_name",
        read_only=True,
        allow_null=True,
    )

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Product

        fields = "__all__"


# =============================================================
#                  PRODUCT DELETE SERIALIZER
# =============================================================


class ProductDeleteSerializer(serializers.ModelSerializer):

    class Meta:
        model = Product
        fields = []


# =============================================================
#              ADD PRODUCT CATEGORY SERIALIZER
# =============================================================


class AddProductCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductCategory

        fields = "__all__"

        read_only_fields = ["company"]

    def validate(self, attrs):

        company = self.context["request"].user

        category_name = attrs.get("category_name")

        queryset = ProductCategory.objects.filter(
            company=company,
            category_name=category_name,
        )

        if self.instance:
            queryset = queryset.exclude(id=self.instance.id)

        if queryset.exists():
            raise serializers.ValidationError(
                {
                    "message": (
                        "Product_Category with the given name "
                        "is already associated with this company."
                    )
                }
            )

        return attrs


# =============================================================
#             LIST PRODUCT CATEGORY SERIALIZER
# =============================================================


class ListProductCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductCategory

        fields = [
            "id",
            "category_name",
            "is_active",
        ]

        read_only_fields = ["company"]


# =============================================================
#           DELETE PRODUCT CATEGORY SERIALIZER
# =============================================================


class ProductCategoryDeleteSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductCategory
        fields = []
