from django.db import transaction

from rest_framework import serializers

from warehouses.models import Warehouse

from .models import (
    Product,
    ProductCategory,
    ProductWarehouseStock,
)

from .business_rules import LIFECYCLE_TRL_MAPPING

# =============================================================
#                 PRODUCT CREATE SERIALIZER
# =============================================================


class ProductCreateSerializer(serializers.ModelSerializer):

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
        allow_null=True,
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )

    rack_name = serializers.CharField(
        source="rack.name",
        read_only=True,
        allow_null=True,
    )

    shelf_name = serializers.CharField(
        source="shelf.name",
        read_only=True,
        allow_null=True,
    )

    stock_quantity = serializers.IntegerField(
        required=False,
        min_value=0,
        write_only=True,
        default=0,
    )

    reserved_quantity = serializers.IntegerField(
        required=False,
        min_value=0,
        write_only=True,
        default=0,
    )

    available_quantity = serializers.IntegerField(
        read_only=True,
    )

    class Meta:

        model = Product

        fields = "__all__"

        read_only_fields = [
            "id",
            "product_uid",
            "company",
            "status",
            "available_quantity",
            "created_at",
            "updated_at",
        ]

    # ---------------------------------------------------------
    # VALIDATION
    # ---------------------------------------------------------

    def validate(self, attrs):

        company = self.context["request"].user

        # -----------------------------------------------------
        # Date Validation
        # -----------------------------------------------------

        start_date = attrs.get("start_date")

        target_date = attrs.get("target_date")

        if start_date and target_date and target_date < start_date:

            raise serializers.ValidationError(
                {
                    "target_date": (
                        "Target date must be greater than "
                        "or equal to the start date."
                    )
                }
            )

        # -----------------------------------------------------
        # Product Category Validation
        # -----------------------------------------------------

        product_category = attrs.get("product_category")

        if product_category:

            if product_category.company_id != company.id:

                raise serializers.ValidationError(
                    {"product_category": ("Invalid product category.")}
                )

        # -----------------------------------------------------
        # Warehouse Validation
        # -----------------------------------------------------

        warehouse = attrs.get("warehouse")

        if warehouse:

            if warehouse.company_id != company.id:

                raise serializers.ValidationError({"warehouse": "Invalid warehouse."})

        # -----------------------------------------------------
        # Department Validation
        # -----------------------------------------------------

        department = attrs.get("department")

        if department:

            if not warehouse:

                raise serializers.ValidationError(
                    {
                        "department": (
                            "Warehouse is required when " "department is selected."
                        )
                    }
                )

            if department.warehouse_id != warehouse.id:

                raise serializers.ValidationError(
                    {
                        "department": (
                            "Department must belong to " "the selected warehouse."
                        )
                    }
                )

        # -----------------------------------------------------
        # Rack Validation
        # -----------------------------------------------------

        rack = attrs.get("rack")

        if rack:

            if not warehouse:

                raise serializers.ValidationError(
                    {"rack": ("Warehouse is required when " "rack is selected.")}
                )

            if rack.warehouse_id != warehouse.id:

                raise serializers.ValidationError(
                    {"rack": ("Rack must belong to " "the selected warehouse.")}
                )

            if (
                department
                and rack.department_id
                and rack.department_id != department.id
            ):

                raise serializers.ValidationError(
                    {"rack": ("Rack must belong to " "the selected department.")}
                )

        # -----------------------------------------------------
        # Shelf Validation
        # -----------------------------------------------------

        shelf = attrs.get("shelf")

        if shelf:

            if not rack:

                raise serializers.ValidationError(
                    {"shelf": ("Rack is required when " "shelf is selected.")}
                )

            if shelf.rack_id != rack.id:

                raise serializers.ValidationError(
                    {"shelf": ("Shelf must belong to " "the selected rack.")}
                )

        # -----------------------------------------------------
        # Stock Validation
        # -----------------------------------------------------

        stock_quantity = attrs.get(
            "stock_quantity",
            0,
        )

        reserved_quantity = attrs.get(
            "reserved_quantity",
            0,
        )

        if reserved_quantity > stock_quantity:

            raise serializers.ValidationError(
                {
                    "reserved_quantity": (
                        "Reserved quantity cannot be " "greater than stock quantity."
                    )
                }
            )

        if (stock_quantity > 0 or reserved_quantity > 0) and not warehouse:

            raise serializers.ValidationError(
                {
                    "warehouse": (
                        "Warehouse is required when "
                        "stock quantity or reserved quantity "
                        "is greater than zero."
                    )
                }
            )

        # -----------------------------------------------------
        # Lifecycle / TRL Validation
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

    # ---------------------------------------------------------
    # CREATE
    # ---------------------------------------------------------

    @transaction.atomic
    def create(self, validated_data):

        stock_quantity = validated_data.pop(
            "stock_quantity",
            0,
        )

        reserved_quantity = validated_data.pop(
            "reserved_quantity",
            0,
        )

        company = self.context["request"].user

        product = Product.objects.create(
            company=company,
            **validated_data,
        )

        # -----------------------------------------------------
        # Create Initial Warehouse Stock
        # -----------------------------------------------------

        if product.warehouse:

            ProductWarehouseStock.objects.create(
                product=product,
                warehouse=product.warehouse,
                department=product.department,
                rack=product.rack,
                shelf=product.shelf,
                quantity=stock_quantity,
                reserved_quantity=reserved_quantity,
            )

        return product


# =============================================================
#                 PRODUCT UPDATE SERIALIZER
# =============================================================


class ProductUpdateSerializer(serializers.ModelSerializer):

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
        allow_null=True,
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )

    rack_name = serializers.CharField(
        source="rack.name",
        read_only=True,
        allow_null=True,
    )

    shelf_name = serializers.CharField(
        source="shelf.name",
        read_only=True,
        allow_null=True,
    )

    stock_quantity = serializers.IntegerField(
        required=False,
        min_value=0,
        write_only=True,
    )

    reserved_quantity = serializers.IntegerField(
        required=False,
        min_value=0,
        write_only=True,
    )

    available_quantity = serializers.IntegerField(
        read_only=True,
    )

    class Meta:

        model = Product

        fields = "__all__"

        read_only_fields = [
            "id",
            "product_uid",
            "company",
            "status",
            "available_quantity",
            "created_at",
            "updated_at",
        ]

    # ---------------------------------------------------------
    # VALIDATION
    # ---------------------------------------------------------

    def validate(self, attrs):

        company = self.context["request"].user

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
                    "target_date": (
                        "Target date must be greater than "
                        "or equal to the start date."
                    )
                }
            )

        # -----------------------------------------------------
        # Product Category Validation
        # -----------------------------------------------------

        product_category = attrs.get(
            "product_category",
            self.instance.product_category,
        )

        if product_category:

            if product_category.company_id != company.id:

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

        if warehouse:

            if warehouse.company_id != company.id:

                raise serializers.ValidationError({"warehouse": "Invalid warehouse."})

        # -----------------------------------------------------
        # Department Validation
        # -----------------------------------------------------

        department = attrs.get(
            "department",
            self.instance.department,
        )

        if department:

            if not warehouse:

                raise serializers.ValidationError(
                    {
                        "department": (
                            "Warehouse is required when " "department is selected."
                        )
                    }
                )

            if department.warehouse_id != warehouse.id:

                raise serializers.ValidationError(
                    {
                        "department": (
                            "Department must belong to " "the selected warehouse."
                        )
                    }
                )

        # -----------------------------------------------------
        # Rack Validation
        # -----------------------------------------------------

        rack = attrs.get(
            "rack",
            self.instance.rack,
        )

        if rack:

            if not warehouse:

                raise serializers.ValidationError(
                    {"rack": ("Warehouse is required when " "rack is selected.")}
                )

            if rack.warehouse_id != warehouse.id:

                raise serializers.ValidationError(
                    {"rack": ("Rack must belong to " "the selected warehouse.")}
                )

            if (
                department
                and rack.department_id
                and rack.department_id != department.id
            ):

                raise serializers.ValidationError(
                    {"rack": ("Rack must belong to " "the selected department.")}
                )

        # -----------------------------------------------------
        # Shelf Validation
        # -----------------------------------------------------

        shelf = attrs.get(
            "shelf",
            self.instance.shelf,
        )

        if shelf:

            if not rack:

                raise serializers.ValidationError(
                    {"shelf": ("Rack is required when " "shelf is selected.")}
                )

            if shelf.rack_id != rack.id:

                raise serializers.ValidationError(
                    {"shelf": ("Shelf must belong to " "the selected rack.")}
                )

        # -----------------------------------------------------
        # Stock Validation
        # -----------------------------------------------------

        current_stock = self.instance.stock_quantity

        current_reserved = self.instance.reserved_quantity

        stock_quantity = attrs.get(
            "stock_quantity",
            current_stock,
        )

        reserved_quantity = attrs.get(
            "reserved_quantity",
            current_reserved,
        )

        if reserved_quantity > stock_quantity:

            raise serializers.ValidationError(
                {
                    "reserved_quantity": (
                        "Reserved quantity cannot be " "greater than stock quantity."
                    )
                }
            )

        if (stock_quantity > 0 or reserved_quantity > 0) and not warehouse:

            raise serializers.ValidationError(
                {
                    "warehouse": (
                        "Warehouse is required when "
                        "stock quantity or reserved quantity "
                        "is greater than zero."
                    )
                }
            )

        # -----------------------------------------------------
        # Lifecycle / TRL Validation
        # -----------------------------------------------------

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

    # ---------------------------------------------------------
    # UPDATE
    # ---------------------------------------------------------

    @transaction.atomic
    def update(self, instance, validated_data):

        stock_quantity = validated_data.pop(
            "stock_quantity",
            None,
        )

        reserved_quantity = validated_data.pop(
            "reserved_quantity",
            None,
        )

        old_warehouse_id = instance.warehouse_id

        old_stock = None

        if old_warehouse_id:

            old_stock = ProductWarehouseStock.objects.filter(
                product=instance,
                warehouse_id=old_warehouse_id,
            ).first()

        # -----------------------------------------------------
        # Update Product Fields
        # -----------------------------------------------------

        for attr, value in validated_data.items():

            setattr(
                instance,
                attr,
                value,
            )

        instance.save()

        new_warehouse_id = instance.warehouse_id

        # -----------------------------------------------------
        # Warehouse Removed
        # -----------------------------------------------------

        if not new_warehouse_id:

            ProductWarehouseStock.objects.filter(
                product=instance,
            ).delete()

            return instance

        # -----------------------------------------------------
        # Warehouse Changed
        # -----------------------------------------------------

        if old_warehouse_id != new_warehouse_id:

            old_quantity = old_stock.quantity if old_stock else 0

            old_reserved = old_stock.reserved_quantity if old_stock else 0

            new_quantity = (
                stock_quantity if stock_quantity is not None else old_quantity
            )

            new_reserved = (
                reserved_quantity if reserved_quantity is not None else old_reserved
            )

            ProductWarehouseStock.objects.filter(
                product=instance,
            ).delete()

            ProductWarehouseStock.objects.create(
                product=instance,
                warehouse=instance.warehouse,
                department=instance.department,
                rack=instance.rack,
                shelf=instance.shelf,
                quantity=new_quantity,
                reserved_quantity=new_reserved,
            )

            return instance

        # -----------------------------------------------------
        # Same Warehouse
        # -----------------------------------------------------

        if stock_quantity is not None or reserved_quantity is not None:

            stock, created = ProductWarehouseStock.objects.get_or_create(
                product=instance,
                warehouse=instance.warehouse,
                defaults={
                    "department": instance.department,
                    "rack": instance.rack,
                    "shelf": instance.shelf,
                    "quantity": (stock_quantity if stock_quantity is not None else 0),
                    "reserved_quantity": (
                        reserved_quantity if reserved_quantity is not None else 0
                    ),
                },
            )

            if not created:

                if stock_quantity is not None:

                    stock.quantity = stock_quantity

                if reserved_quantity is not None:

                    stock.reserved_quantity = reserved_quantity

                stock.department = instance.department
                stock.rack = instance.rack
                stock.shelf = instance.shelf

                stock.save()

        else:

            # -------------------------------------------------
            # Update Stock Location if Product Location Changed
            # -------------------------------------------------

            stock = ProductWarehouseStock.objects.filter(
                product=instance,
                warehouse=instance.warehouse,
            ).first()

            if stock:

                stock.department = instance.department
                stock.rack = instance.rack
                stock.shelf = instance.shelf

                stock.save()

        return instance


# =============================================================
#                   PRODUCT LIST SERIALIZER
# =============================================================


class ProductListSerializer(serializers.ModelSerializer):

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

    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )

    rack_name = serializers.CharField(
        source="rack.name",
        read_only=True,
        allow_null=True,
    )

    shelf_name = serializers.CharField(
        source="shelf.name",
        read_only=True,
        allow_null=True,
    )

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
    )

    # ---------------------------------------------------------
    # Stock Properties
    # ---------------------------------------------------------

    stock_quantity = serializers.IntegerField(
        read_only=True,
    )

    reserved_quantity = serializers.IntegerField(
        read_only=True,
    )

    available_quantity = serializers.IntegerField(
        read_only=True,
    )

    class Meta:

        model = Product

        fields = [
            "id",
            "product_uid",
            "name",
            "sku",
            "product_category",
            "product_category_name",
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "company",
            "company_name",
            "description",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "price",
            "cost_price",
            "qr_code",
            "expire_date",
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
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "product_uid",
            "product_category_name",
            "warehouse_name",
            "department_name",
            "rack_name",
            "shelf_name",
            "company",
            "company_name",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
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

    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )

    rack_name = serializers.CharField(
        source="rack.name",
        read_only=True,
        allow_null=True,
    )

    shelf_name = serializers.CharField(
        source="shelf.name",
        read_only=True,
        allow_null=True,
    )

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
    )

    # ---------------------------------------------------------
    # Stock Properties
    # ---------------------------------------------------------

    stock_quantity = serializers.IntegerField(
        read_only=True,
    )

    reserved_quantity = serializers.IntegerField(
        read_only=True,
    )

    available_quantity = serializers.IntegerField(
        read_only=True,
    )

    class Meta:

        model = Product

        fields = "__all__"

        read_only_fields = [
            "id",
            "product_uid",
            "company",
            "company_name",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "created_at",
            "updated_at",
        ]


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

        read_only_fields = [
            "id",
            "company",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        company = self.context["request"].user

        category_name = attrs.get("category_name")

        # -----------------------------------------------------
        # Case-Insensitive Duplicate Check
        # -----------------------------------------------------

        queryset = ProductCategory.objects.filter(
            company=company,
            category_name__iexact=category_name,
        )

        if self.instance:

            queryset = queryset.exclude(id=self.instance.id)

        if queryset.exists():

            raise serializers.ValidationError(
                {
                    "category_name": (
                        "Product category with the given "
                        "name already exists for this company."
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
            "description",
            "is_active",
        ]


# =============================================================
#           DELETE PRODUCT CATEGORY SERIALIZER
# =============================================================


class ProductCategoryDeleteSerializer(serializers.ModelSerializer):

    class Meta:

        model = ProductCategory

        fields = []

# ==============================================================
#       STOCK MOVEMENT FROM ONE WAREHOUSE TO ANOTHER
# ==============================================================

class ProductStockTransferSerializer(serializers.Serializer):

    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())

    from_warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all()
    )

    to_warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())

    quantity = serializers.IntegerField(min_value=1)

    remarks = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate(self, attrs):

        company = self.context["request"].user

        product = attrs["product"]
        from_warehouse = attrs["from_warehouse"]
        to_warehouse = attrs["to_warehouse"]

        if product.company_id != company.id:

            raise serializers.ValidationError(
                {"product": ("Product does not belong " "to your company.")}
            )

        if from_warehouse.company_id != company.id:

            raise serializers.ValidationError(
                {
                    "from_warehouse": (
                        "Source warehouse does not " "belong to your company."
                    )
                }
            )

        if to_warehouse.company_id != company.id:

            raise serializers.ValidationError(
                {
                    "to_warehouse": (
                        "Destination warehouse does not " "belong to your company."
                    )
                }
            )

        if from_warehouse.id == to_warehouse.id:

            raise serializers.ValidationError(
                {
                    "to_warehouse": (
                        "Source and destination " "warehouses must be different."
                    )
                }
            )

        return attrs
