from rest_framework import serializers
from django.db import transaction
from django.core.exceptions import ValidationError as DjangoValidationError

from .models import (
    ComponentCategory,
    Component,
    ComponentDocument,
    ComponentWarehouseStock,
    ComponentSerial,
    ComponentStockMovement,
)
from warehouses.models import (
    Warehouse,
    WarehouseDepartment,
    Rack,
    Shelf,
)


# ===================================================
#                 Component Category
# ===================================================
class ComponentCategorySerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    class Meta:
        model = ComponentCategory
        fields = [
            "id",
            "company",
            "company_name",
            "name",
            "code",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "company_name",
            "code",
            "created_at",
            "updated_at",
        ]


# ===================================================
#              Component Warehouse Stock
# ===================================================
class ComponentWarehouseStockSerializer(serializers.ModelSerializer):
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    rack_name = serializers.CharField(source="rack.name", read_only=True)
    shelf_name = serializers.CharField(source="shelf.name", read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)
    is_stock_low = serializers.BooleanField(read_only=True)

    class Meta:
        model = ComponentWarehouseStock
        fields = [
            "id",
            "component",
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "quantity",
            "unit_of_measure",
            "reserved_quantity",
            "reorder_level",
            "maximum_stock_level",
            "available_quantity",
            "is_stock_low",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "component",
            "warehouse_name",
            "department_name",
            "rack_name",
            "shelf_name",
            "available_quantity",
            "is_stock_low",
            "created_at",
            "updated_at",
            "is_active",
        ]


# ===================================================
#                    Component
# ===================================================
class ComponentSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    photo = serializers.SerializerMethodField()
    warehouse_stocks = ComponentWarehouseStockSerializer(many=True, required=False)

    class Meta:
        model = Component
        fields = [
            "id",
            "company",
            "company_name",
            "category",
            "category_name",
            "component_name",
            "component_code",
            "part_number",
            "manufacturer",
            "model_number",
            "device",
            "description",
            "target_spec_rating",
            "responsible_engineer",
            "status",
            "is_active",
            "photo",
            "warehouse_stocks",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "company_name",
            "category_name",
            "component_code",
            "photo",
            "created_at",
            "updated_at",
        ]

    def get_photo(self, obj):
        document = obj.documents.filter(
            document_type=ComponentDocument.DocumentType.IMAGE, is_active=True
        ).first()
        if document and document.document:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(document.document.url)
            return document.document.url
        return None

    def create(self, validated_data):
        warehouse_stocks_data = validated_data.pop("warehouse_stocks", [])
        component = Component.objects.create(**validated_data)

        for stock_data in warehouse_stocks_data:
            ComponentWarehouseStock.objects.create(component=component, **stock_data)

        return component

    def update(self, instance, validated_data):
        validated_data.pop("warehouse_stocks", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance


# ================================================================
#               Component Serial Serializer
# =================================================================
class ComponentSerialSerializer(serializers.ModelSerializer):
    component_name = serializers.CharField(
        source="component.component_name",
        read_only=True,
    )
    component_code = serializers.CharField(
        source="component.component_code",
        read_only=True,
    )
    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
    )
    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
    )
    rack_name = serializers.CharField(
        source="rack.name",
        read_only=True,
    )
    shelf_name = serializers.CharField(
        source="shelf.name",
        read_only=True,
    )

    class Meta:
        model = ComponentSerial
        fields = [
            "id",
            "company",
            "component",
            "component_name",
            "component_code",
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "stock_movement",
            "serial_number",
            "status",
            "batch_number",
            "received_date",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "component_name",
            "component_code",
            "warehouse_name",
            "department_name",
            "rack_name",
            "shelf_name",
            "created_at",
            "updated_at",
        ]


# ===================================================
#                 Component Document
# ===================================================
class ComponentDocumentSerializer(serializers.ModelSerializer):
    component_name = serializers.CharField(
        source="component.component_name", read_only=True
    )

    class Meta:
        model = ComponentDocument
        fields = [
            "id",
            "component",
            "component_name",
            "document_type",
            "document",
            "title",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "component_name",
            "created_at",
            "updated_at",
        ]


# ===================================================
#              Component Stock Movement
# ===================================================
class ComponentStockMovementSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    component_name = serializers.CharField(
        source="component.component_name", read_only=True
    )
    component_code = serializers.CharField(
        source="component.component_code", read_only=True
    )
    from_warehouse_name = serializers.CharField(
        source="from_warehouse.name", read_only=True
    )
    from_warehouse_code = serializers.CharField(
        source="from_warehouse.code", read_only=True
    )
    to_warehouse_name = serializers.CharField(
        source="to_warehouse.name", read_only=True
    )
    to_warehouse_code = serializers.CharField(
        source="to_warehouse.code", read_only=True
    )
    unit_of_measure = serializers.SerializerMethodField()

    class Meta:
        model = ComponentStockMovement
        fields = [
            "id",
            "company",
            "company_name",
            "component",
            "component_name",
            "component_code",
            "movement_type",
            "from_warehouse",
            "from_warehouse_name",
            "from_warehouse_code",
            "to_warehouse",
            "to_warehouse_name",
            "to_warehouse_code",
            "quantity",
            "unit_of_measure",
            "batch_number",
            "reference_number",
            "transaction_date",
            "remarks",
            "created_at",
            "supplier",
            "po_number",
            "invoice_number",
        ]
        read_only_fields = [
            "id",
            "company",
            "company_name",
            "component_name",
            "component_code",
            "from_warehouse_name",
            "from_warehouse_code",
            "to_warehouse_name",
            "to_warehouse_code",
            "unit_of_measure",
            "batch_number",
            "reference_number",
            "created_at",
        ]

    def get_unit_of_measure(self, obj):
        warehouse = obj.to_warehouse or obj.from_warehouse
        if not warehouse:
            return None
        stock = ComponentWarehouseStock.objects.filter(
            component=obj.component, warehouse=warehouse
        ).first()
        if stock:
            return stock.unit_of_measure
        return None

    def create(self, validated_data):

        try:
            with transaction.atomic():
                movement = ComponentStockMovement(**validated_data)
                movement.save()
                return movement
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict)


# ===================================================
#           Product Component Usage (consume stock)
# ===================================================
class ProductComponentUsageSerializer(serializers.Serializer):
    component = serializers.PrimaryKeyRelatedField(queryset=Component.objects.all())
    warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())
    quantity = serializers.IntegerField(min_value=1)

    def validate(self, attrs):
        component = attrs["component"]
        warehouse = attrs["warehouse"]
        quantity = attrs["quantity"]

        if component.company_id != warehouse.company_id:
            raise serializers.ValidationError(
                {
                    "warehouse": "Warehouse must belong to the same company as the component."
                }
            )

        stock = ComponentWarehouseStock.objects.filter(
            component=component, warehouse=warehouse
        ).first()

        if not stock or stock.available_quantity < quantity:
            available = stock.available_quantity if stock else 0
            raise serializers.ValidationError(
                {
                    "quantity": (
                        f"Insufficient stock. Available: {available}, "
                        f"requested: {quantity}"
                    )
                }
            )

        attrs["stock"] = stock
        return attrs

    def create(self, validated_data):
        component = validated_data["component"]
        warehouse = validated_data["warehouse"]
        quantity = validated_data["quantity"]

        movement = ComponentStockMovement(
            company=component.company,
            component=component,
            movement_type=ComponentStockMovement.MovementType.STOCK_OUT,
            from_warehouse=warehouse,
            quantity=quantity,
        )
        movement.save()
        return movement
