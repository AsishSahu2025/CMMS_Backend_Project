from rest_framework import serializers

from .models import (
    Component,
    ComponentCategory,
    ComponentDocument,
    ComponentWarehouseStock,
    ComponentStockMovement,
)


class ComponentCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = ComponentCategory
        fields = [
            "id",
            "company",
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
            "code",
            "created_at",
            "updated_at",
        ]


class ComponentSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(source="category.name", read_only=True)
    category_code = serializers.CharField(source="category.code", read_only=True)
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    class Meta:
        model = Component
        fields = [
            "id",
            "company",
            "company_name",
            "category",
            "category_name",
            "category_code",
            "component_name",
            "component_code",
            "part_number",
            "manufacturer",
            "model_number",
            "description",
            "target_spec_rating",
            "unit_of_measure",
            "responsible_engineer",
            "priority",
            "status",
            "target_completion",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "company_name",
            "category_name",
            "category_code",
            "component_code",
            "created_at",
            "updated_at",
        ]


class ComponentDocumentSerializer(serializers.ModelSerializer):

    component_name = serializers.CharField(
        source="component.component_name", read_only=True
    )
    component_code = serializers.CharField(
        source="component.component_code", read_only=True
    )

    class Meta:
        model = ComponentDocument
        fields = [
            "id",
            "component",
            "component_name",
            "component_code",
            "document_type",
            "document",
            "title",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "component_name",
            "component_code",
            "created_at",
            "updated_at",
        ]


class ComponentWarehouseStockSerializer(serializers.ModelSerializer):

    component_name = serializers.CharField(
        source="component.component_name", read_only=True
    )
    component_code = serializers.CharField(
        source="component.component_code", read_only=True
    )
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    rack_name = serializers.CharField(source="rack.name", read_only=True)
    rack_code = serializers.CharField(source="rack.code", read_only=True)
    shelf_name = serializers.CharField(source="shelf.name", read_only=True)
    shelf_code = serializers.CharField(source="shelf.code", read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)
    is_stock_low = serializers.BooleanField(read_only=True)

    class Meta:
        model = ComponentWarehouseStock
        fields = [
            "id",
            "component",
            "component_name",
            "component_code",
            "warehouse",
            "warehouse_name",
            "warehouse_code",
            "department",
            "department_name",
            "rack",
            "rack_code",
            "rack_name",
            "shelf",
            "shelf_name",
            "shelf_code",
            "quantity",
            "reserved_quantity",
            "available_quantity",
            "reorder_level",
            "maximum_stock_level",
            "is_stock_low",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "component_name",
            "component_code",
            "warehouse_name",
            "warehouse_code",
            "department_name",
            "rack_name",
            "rack_code",
            "shelf_name",
            "shelf_code",
            "available_quantity",
            "is_stock_low",
            "created_at",
            "updated_at",
        ]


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
            "unit",
            "batch_number",
            "reference_number",
            "transaction_date",
            "remarks",
            "created_at",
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
            "batch_number",
            "reference_number",
            "created_at",
        ]
