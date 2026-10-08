from django.db import transaction
from rest_framework import serializers

from components.models import ComponentStockMovement, ComponentWarehouseStock
from components.serializers import ProductComponentUsageSerializer
from raw_materials.models import RawMaterialStockMovement, RawMaterialWarehouseStock
from raw_materials.serializers import ProductRawMaterialUsageSerializer
from warehouses.models import Warehouse

from .models import (
    Product,
    ProductCategory,
    ProductComponent,
    ProductRawMaterial,
    ProductWarehouseStock,
    ProductStockMovement,
    ProductDocument,
    TrlChoices,
)


class ProductCategorySerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    class Meta:
        model = ProductCategory
        fields = [
            "id",
            "company",
            "company_name",
            "category_name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company_name",
            "created_at",
            "updated_at",
        ]


class ProductWarehouseStockSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    rack_name = serializers.CharField(source="rack.name", read_only=True)
    shelf_name = serializers.CharField(source="shelf.name", read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProductWarehouseStock
        fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "quantity",
            "reserved_quantity",
            "available_quantity",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "warehouse_name",
            "department_name",
            "rack_name",
            "shelf_name",
            "available_quantity",
            "created_at",
            "updated_at",
        ]


from django.db import transaction
from rest_framework import serializers

from .models import Product, ProductWarehouseStock
from warehouses.models import Warehouse


class ProductCreateSerializer(serializers.ModelSerializer):

    warehouse_stocks = ProductWarehouseStockSerializer(many=True, required=False)

    class Meta:
        model = Product

        fields = [
            "id",
            "product_code",
            "product_category",
            "name",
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
            "sku",
            "qr_code",
            "expire_date",
            "is_active",
            "warehouse_stocks",
        ]

        read_only_fields = [
            "id",
            "product_code",
        ]

    def validate_name(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError("Product name is required.")

        return value

    def validate_description(self, value):

        if value is not None:
            value = value.strip()

        return value

    def validate_product_version(self, value):

        if value is not None:
            value = value.strip()

            if not value:
                raise serializers.ValidationError("Product version cannot be empty.")

        return value

    def validate_bom_version(self, value):

        if value is not None:
            value = value.strip()

            if not value:
                raise serializers.ValidationError("BOM version cannot be empty.")

        return value

    def validate_current_trl(self, value):
        valid_values = [choice[0] for choice in TrlChoices.choices]

        if value is not None and value not in valid_values:
            raise serializers.ValidationError(
                "Invalid Current TRL value."
            )

        return value


    def validate_target_trl(self, value):
        valid_values = [choice[0] for choice in TrlChoices.choices]

        if value is not None and value not in valid_values:
            raise serializers.ValidationError(
                "Invalid Target TRL value."
            )

        return value

    def validate_warehouse_stocks(self, value):

        request = self.context.get("request")

        if not request:
            return value

        company = request.user
        warehouse_ids = set()

        for stock in value:

            warehouse = stock.get("warehouse")

            if not warehouse:
                raise serializers.ValidationError("Warehouse is required.")

            if warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {
                        "warehouse": (
                            "Warehouse must belong to the same "
                            "company as the product."
                        )
                    }
                )

            if warehouse.id in warehouse_ids:
                raise serializers.ValidationError(
                    {
                        "warehouse": (
                            "The same warehouse cannot be added " "more than once."
                        )
                    }
                )

            warehouse_ids.add(warehouse.id)

            department = stock.get("department")

            if department and department.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {
                        "department": (
                            "Department must belong to the " "selected warehouse."
                        )
                    }
                )

            rack = stock.get("rack")

            if rack and rack.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {"rack": ("Rack must belong to the " "selected warehouse.")}
                )

            shelf = stock.get("shelf")

            if shelf:

                if not rack:
                    raise serializers.ValidationError(
                        {"shelf": ("Rack is required when shelf " "is selected.")}
                    )

                if shelf.rack_id != rack.id:
                    raise serializers.ValidationError(
                        {"shelf": ("Shelf must belong to the " "selected rack.")}
                    )

            quantity = stock.get("quantity", 0)
            reserved_quantity = stock.get("reserved_quantity", 0)

            if quantity < 0:
                raise serializers.ValidationError(
                    {"quantity": ("Quantity cannot be negative.")}
                )

            if reserved_quantity < 0:
                raise serializers.ValidationError(
                    {"reserved_quantity": ("Reserved quantity cannot be negative.")}
                )

            if reserved_quantity > quantity:
                raise serializers.ValidationError(
                    {
                        "reserved_quantity": (
                            "Reserved quantity cannot be " "greater than quantity."
                        )
                    }
                )

        return value

    def validate(self, attrs):
        current_trl = attrs.get(
            "current_trl",
            self.instance.current_trl if self.instance else None
        )

        target_trl = attrs.get(
            "target_trl",
            self.instance.target_trl if self.instance else None
        )

        if current_trl and target_trl:
            current_level = int(current_trl.split()[-1])
            target_level = int(target_trl.split()[-1])

            if current_level > target_level:
                raise serializers.ValidationError(
                    {
                        "target_trl": "Target TRL cannot be less than Current TRL."
                    }
                )

        start_date = attrs.get(
            "start_date",
            self.instance.start_date if self.instance else None
        )

        target_date = attrs.get(
            "target_date",
            self.instance.target_date if self.instance else None
        )

        if start_date and target_date and target_date < start_date:
            raise serializers.ValidationError(
                {
                    "target_date": "Target date cannot be earlier than start date."
                }
            )

        return attrs

    @transaction.atomic
    def create(self, validated_data):

        warehouse_stocks_data = validated_data.pop("warehouse_stocks", [])

        request = self.context.get("request")

        if not request:
            raise serializers.ValidationError("Request context is required.")

        company = request.user

        product = Product.objects.create(company=company, **validated_data)

        for stock_data in warehouse_stocks_data:

            ProductWarehouseStock.objects.create(product=product, **stock_data)

        return product


class ProductUpdateSerializer(serializers.ModelSerializer):

    warehouse_stocks = ProductWarehouseStockSerializer(many=True, required=False)

    components = ProductComponentUsageSerializer(many=True, required=False)

    raw_materials = ProductRawMaterialUsageSerializer(many=True, required=False)

    class Meta:
        model = Product
        fields = [
            "product_category",
            "name",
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
            "sku",
            "qr_code",
            "expire_date",
            "is_active",
            "warehouse_stocks",
            "components",
            "raw_materials",
        ]

    def validate_warehouse_stocks(self, value):
        request = self.context.get("request")

        if not request:
            return value

        company = request.user
        warehouse_ids = set()

        for stock in value:
            warehouse = stock.get("warehouse")

            if not warehouse:
                raise serializers.ValidationError("Warehouse is required.")

            if warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {
                        "warehouse": (
                            "Warehouse must belong to the same "
                            "company as the product."
                        )
                    }
                )

            if warehouse.id in warehouse_ids:
                raise serializers.ValidationError(
                    {
                        "warehouse": (
                            "The same warehouse cannot be added " "more than once."
                        )
                    }
                )

            warehouse_ids.add(warehouse.id)

            department = stock.get("department")

            if department and department.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {
                        "department": (
                            "Department must belong to the " "selected warehouse."
                        )
                    }
                )

            rack = stock.get("rack")

            if rack and rack.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {"rack": ("Rack must belong to the " "selected warehouse.")}
                )

            shelf = stock.get("shelf")

            if shelf:
                if not rack:
                    raise serializers.ValidationError(
                        {"shelf": ("Rack is required when shelf " "is selected.")}
                    )

                if shelf.rack_id != rack.id:
                    raise serializers.ValidationError(
                        {"shelf": ("Shelf must belong to the " "selected rack.")}
                    )

            quantity = stock.get("quantity", 0)
            reserved_quantity = stock.get("reserved_quantity", 0)

            if reserved_quantity > quantity:
                raise serializers.ValidationError(
                    {
                        "reserved_quantity": (
                            "Reserved quantity cannot be " "greater than quantity."
                        )
                    }
                )

        return value

    def validate_name(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError("Product name is required.")

        return value

    def validate_description(self, value):

        if value is not None:
            value = value.strip()

        return value

    def validate_product_version(self, value):

        if value is not None:
            value = value.strip()

            if not value:
                raise serializers.ValidationError("Product version cannot be empty.")

        return value

    def validate_bom_version(self, value):

        if value is not None:
            value = value.strip()

            if not value:
                raise serializers.ValidationError("BOM version cannot be empty.")

        return value

    def validate_current_trl(self, value):
        if value is not None:
            valid_trl_values = [
                choice[0]
                for choice in TrlChoices.choices
            ]

            if value not in valid_trl_values:
                raise serializers.ValidationError(
                    "Current TRL must be a valid TRL value."
                )

        return value


    def validate_target_trl(self, value):
        if value is not None:
            valid_trl_values = [
                choice[0]
                for choice in TrlChoices.choices
            ]

            if value not in valid_trl_values:
                raise serializers.ValidationError(
                    "Target TRL must be a valid TRL value."
                )

        return value

    def validate(self, attrs):
        current_trl = attrs.get(
            "current_trl",
            self.instance.current_trl if self.instance else None
        )

        target_trl = attrs.get(
            "target_trl",
            self.instance.target_trl if self.instance else None
        )

        valid_trl_values = [
            choice[0]
            for choice in TrlChoices.choices
        ]

        if current_trl and current_trl not in valid_trl_values:
            raise serializers.ValidationError(
                {
                    "current_trl": "Current TRL must be a valid TRL value."
                }
            )

        if target_trl and target_trl not in valid_trl_values:
            raise serializers.ValidationError(
                {
                    "target_trl": "Target TRL must be a valid TRL value."
                }
            )

        if current_trl and target_trl:
            current_level = int(current_trl.split()[-1])
            target_level = int(target_trl.split()[-1])

            if current_level > target_level:
                raise serializers.ValidationError(
                    {
                        "target_trl": "Target TRL cannot be less than Current TRL."
                    }
                )

        return attrs

    def validate_components(self, value):
        request = self.context.get("request")

        if not request:
            return value

        company = request.user

        for item in value:
            component = item["component"]
            warehouse = item.get("warehouse")

            if component.company_id != company.id:
                raise serializers.ValidationError(
                    {"component": "Component must belong to the same company."}
                )

            if warehouse and warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {"warehouse": "Warehouse must belong to the same company."}
                )

        return value

    def validate_raw_materials(self, value):
        request = self.context.get("request")

        if not request:
            return value

        company = request.user

        for item in value:
            raw_material = item["raw_material"]
            warehouse = item["warehouse"]

            if raw_material.company_id != company.id:
                raise serializers.ValidationError(
                    {
                        "raw_material": (
                            "Raw material must belong to the " "same company."
                        )
                    }
                )

            if warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {"warehouse": ("Warehouse must belong to the " "same company.")}
                )

        return value

    @transaction.atomic
    def update(self, instance, validated_data):

        request = self.context.get("request")

        if not request:
            raise serializers.ValidationError("Request context is required.")

        company = request.user

        warehouse_stocks_data = validated_data.pop("warehouse_stocks", None)

        components_data = validated_data.pop("components", [])

        raw_materials_data = validated_data.pop("raw_materials", [])

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()

        # ---------------------------------------------------------
        # PRODUCT WAREHOUSE STOCK
        # ---------------------------------------------------------

        if warehouse_stocks_data is not None:

            existing_stock_ids = set(
                instance.warehouse_stocks.values_list("id", flat=True)
            )

            received_stock_ids = set()

            for original_stock_data in warehouse_stocks_data:

                stock_data = original_stock_data.copy()

                stock_id = stock_data.pop("id", None)

                if stock_id:

                    try:
                        stock = ProductWarehouseStock.objects.get(
                            id=stock_id, product=instance
                        )

                    except ProductWarehouseStock.DoesNotExist:
                        raise serializers.ValidationError(
                            {
                                "warehouse_stocks": (
                                    f"Warehouse stock with id "
                                    f"{stock_id} does not belong "
                                    f"to this product."
                                )
                            }
                        )

                    for attr, value in stock_data.items():
                        setattr(stock, attr, value)

                    stock.save()

                    received_stock_ids.add(stock.id)

                else:

                    warehouse = stock_data["warehouse"]

                    existing_stock = ProductWarehouseStock.objects.filter(
                        product=instance, warehouse=warehouse
                    ).first()

                    if existing_stock:

                        for attr, value in stock_data.items():
                            setattr(existing_stock, attr, value)

                        existing_stock.save()

                        received_stock_ids.add(existing_stock.id)

                    else:

                        stock = ProductWarehouseStock.objects.create(
                            product=instance, **stock_data
                        )

                        received_stock_ids.add(stock.id)

            stock_ids_to_delete = existing_stock_ids - received_stock_ids

            if stock_ids_to_delete:

                ProductWarehouseStock.objects.filter(
                    product=instance, id__in=stock_ids_to_delete
                ).delete()

        # ---------------------------------------------------------
        # COMPONENT STOCK CONSUMPTION
        # ---------------------------------------------------------

        for item in components_data:

            component = item["component"]
            warehouse = item["warehouse"]
            quantity = item["quantity"]
            unit = item.get("unit", "PCS")

            stock = (
                ComponentWarehouseStock.objects.select_for_update()
                .filter(component=component, warehouse=warehouse)
                .first()
            )

            if not stock:
                raise serializers.ValidationError(
                    {
                        "components": (
                            f"No stock found for component "
                            f"{component.id} in warehouse "
                            f"{warehouse.id}."
                        )
                    }
                )

            available_quantity = stock.quantity - stock.reserved_quantity

            if quantity > available_quantity:
                raise serializers.ValidationError(
                    {
                        "components": (
                            f"Insufficient stock for component "
                            f"{component.id}. Available quantity: "
                            f"{available_quantity}, requested: "
                            f"{quantity}."
                        )
                    }
                )

            stock.quantity -= quantity
            stock.save()

            ComponentStockMovement.objects.create(
                company=company,
                component=component,
                movement_type=(ComponentStockMovement.MovementType.STOCK_OUT),
                from_warehouse=warehouse,
                to_warehouse=None,
                quantity=quantity,
                remarks=(
                    f"Component used for product "
                    f"{instance.product_code} - "
                    f"{instance.name}"
                ),
            )

            ProductComponent.objects.create(
                product=instance,
                component=component,
                quantity=quantity,
                unit=unit,
                is_optional=False,
                is_active=True,
                remarks=(f"Used for product " f"{instance.product_code}"),
            )

        # ---------------------------------------------------------
        # RAW MATERIAL STOCK CONSUMPTION
        # ---------------------------------------------------------

        for item in raw_materials_data:

            raw_material = item["raw_material"]
            warehouse = item["warehouse"]
            quantity = item["quantity"]

            stock = (
                RawMaterialWarehouseStock.objects.select_for_update()
                .filter(raw_material=raw_material, warehouse=warehouse)
                .first()
            )

            if not stock:
                raise serializers.ValidationError(
                    {
                        "raw_materials": (
                            f"No stock found for raw material "
                            f"{raw_material.id} in warehouse "
                            f"{warehouse.id}."
                        )
                    }
                )

            available_quantity = stock.quantity - stock.reserved_quantity

            if quantity > available_quantity:
                raise serializers.ValidationError(
                    {
                        "raw_materials": (
                            f"Insufficient stock for raw material "
                            f"{raw_material.id}. Available quantity: "
                            f"{available_quantity}, requested: "
                            f"{quantity}."
                        )
                    }
                )

            stock.quantity -= quantity
            stock.save()

            RawMaterialStockMovement.objects.create(
                company=company,
                raw_material=raw_material,
                movement_type=(RawMaterialStockMovement.MovementType.STOCK_OUT),
                from_warehouse=warehouse,
                to_warehouse=None,
                quantity=quantity,
                remarks=(
                    f"Raw material used for product "
                    f"{instance.product_code} - "
                    f"{instance.name}"
                ),
            )

            ProductRawMaterial.objects.create(
                product=instance,
                raw_material=raw_material,
                quantity=quantity,
                unit=raw_material.unit,
                is_optional=False,
                is_active=True,
                remarks=(f"Used for product " f"{instance.product_code}"),
            )

        return instance


class ProductListSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    product_category_name = serializers.CharField(
        source="product_category.category_name", read_only=True
    )

    stock_quantity = serializers.IntegerField(read_only=True)
    reserved_quantity = serializers.IntegerField(read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)

    components = serializers.SerializerMethodField()
    raw_materials = serializers.SerializerMethodField()

    component_count = serializers.SerializerMethodField()
    raw_material_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "product_code",
            "name",
            "description",
            "company",
            "company_name",
            "product_category",
            "product_category_name",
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
            "sku",
            "qr_code",
            "expire_date",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "component_count",
            "raw_material_count",
            "components",
            "raw_materials",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def get_components(self, obj):
        components = ProductComponent.objects.filter(
            product=obj, is_active=True
        ).select_related("component")

        return ProductComponentSerializer(
            components, many=True, context=self.context
        ).data

    def get_raw_materials(self, obj):
        raw_materials = ProductRawMaterial.objects.filter(
            product=obj, is_active=True
        ).select_related("raw_material")

        return ProductRawMaterialSerializer(
            raw_materials, many=True, context=self.context
        ).data

    def get_component_count(self, obj):
        return ProductComponent.objects.filter(product=obj, is_active=True).count()

    def get_raw_material_count(self, obj):
        return ProductRawMaterial.objects.filter(product=obj, is_active=True).count()


class ProductDetailSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    product_category_name = serializers.CharField(
        source="product_category.category_name", read_only=True
    )
    stock_quantity = serializers.IntegerField(read_only=True)
    reserved_quantity = serializers.IntegerField(read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)

    warehouse_stocks = ProductWarehouseStockSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "product_code",
            "name",
            "description",
            "company",
            "company_name",
            "product_category",
            "product_category_name",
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
            "sku",
            "qr_code",
            "expire_date",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "warehouse_stocks",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "company_name",
            "product_category_name",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "warehouse_stocks",
            "created_at",
            "updated_at",
        ]


class ProductDeleteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "product_code",
            "name",
            "is_active",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "name",
            "is_active",
        ]


class ProductComponentSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    component_name = serializers.CharField(
        source="component.component_name", read_only=True
    )

    class Meta:
        model = ProductComponent
        fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "component",
            "component_name",
            "quantity",
            "unit",
            "is_optional",
            "remarks",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "product_name",
            "component_name",
            "created_at",
            "updated_at",
        ]


class ProductRawMaterialSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True
    )

    class Meta:
        model = ProductRawMaterial
        fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "raw_material",
            "raw_material_name",
            "quantity",
            "unit",
            "is_optional",
            "remarks",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "product_name",
            "raw_material_name",
            "created_at",
            "updated_at",
        ]


class ProductStockMovementSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    from_warehouse_name = serializers.CharField(
        source="from_warehouse.name", read_only=True
    )
    to_warehouse_name = serializers.CharField(
        source="to_warehouse.name", read_only=True
    )

    class Meta:
        model = ProductStockMovement
        fields = [
            "id",
            "company",
            "company_name",
            "product",
            "product_code",
            "product_name",
            "movement_type",
            "from_warehouse",
            "from_warehouse_name",
            "to_warehouse",
            "to_warehouse_name",
            "quantity",
            "remarks",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "company_name",
            "product_code",
            "product_name",
            "from_warehouse_name",
            "to_warehouse_name",
            "created_at",
        ]


class ProductStockTransferSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    from_warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all()
    )
    to_warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())
    quantity = serializers.IntegerField(min_value=1)
    remarks = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate(self, attrs):
        if attrs["from_warehouse"].id == attrs["to_warehouse"].id:
            raise serializers.ValidationError(
                {
                    "to_warehouse": (
                        "Source and destination warehouses " "cannot be the same."
                    )
                }
            )

        product = attrs["product"]
        from_warehouse = attrs["from_warehouse"]
        to_warehouse = attrs["to_warehouse"]

        if product.company_id != from_warehouse.company_id:
            raise serializers.ValidationError(
                {
                    "from_warehouse": (
                        "Source warehouse must belong to the same "
                        "company as the product."
                    )
                }
            )

        if product.company_id != to_warehouse.company_id:
            raise serializers.ValidationError(
                {
                    "to_warehouse": (
                        "Destination warehouse must belong to the same "
                        "company as the product."
                    )
                }
            )

        return attrs


class ProductDocumentSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    document_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductDocument
        fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "document_type",
            "document",
            "document_url",
            "title",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "product_name",
            "document_url",
            "created_at",
            "updated_at",
        ]

    def get_document_url(self, obj):
        if not obj.document:
            return None

        request = self.context.get("request")

        if request:
            return request.build_absolute_uri(obj.document.url)

        return obj.document.url
