from rest_framework import serializers

from .models import (
    ComponentCategory,
    Component,
    ComponentDocument,
    ComponentWarehouseStock,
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

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True
    )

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

    component_name = serializers.CharField(
        source="component.component_name",
        read_only=True
    )

    component_code = serializers.CharField(
        source="component.component_code",
        read_only=True
    )

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True
    )

    rack_name = serializers.CharField(
        source="rack.name",
        read_only=True
    )

    shelf_name = serializers.CharField(
        source="shelf.name",
        read_only=True
    )

    available_quantity = serializers.IntegerField(
        read_only=True
    )

    is_stock_low = serializers.BooleanField(
        read_only=True
    )

    class Meta:
        model = ComponentWarehouseStock
        fields = [
            "id",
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
            "department_name",
            "rack_name",
            "shelf_name",
            "available_quantity",
            "is_stock_low",
            "created_at",
            "updated_at",
        ]


# ===================================================
#                    Component
# ===================================================
class ComponentSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        write_only=True,
        required=True
    )

    department = serializers.PrimaryKeyRelatedField(
        queryset=WarehouseDepartment.objects.all(),
        write_only=True,
        required=False,
        allow_null=True
    )

    rack = serializers.PrimaryKeyRelatedField(
        queryset=Rack.objects.all(),
        write_only=True,
        required=False,
        allow_null=True
    )

    shelf = serializers.PrimaryKeyRelatedField(
        queryset=Shelf.objects.all(),
        write_only=True,
        required=False,
        allow_null=True
    )

    quantity = serializers.IntegerField(
        write_only=True,
        required=False,
        default=0,
        min_value=0
    )

    reserved_quantity = serializers.IntegerField(
        write_only=True,
        required=False,
        default=0,
        min_value=0
    )

    reorder_level = serializers.IntegerField(
        write_only=True,
        required=False,
        default=0,
        min_value=0
    )

    maximum_stock_level = serializers.IntegerField(
        write_only=True,
        required=False,
        default=0,
        min_value=0
    )

    transaction_date = serializers.DateTimeField(
        write_only=True,
        required=False
    )

    remarks = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        allow_null=True
    )

    warehouse_stocks = ComponentWarehouseStockSerializer(
        many=True,
        read_only=True
    )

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
            "description",
            "target_spec_rating",
            "unit_of_measure",
            "responsible_engineer",
            "priority",
            "status",
            "target_completion",
            "is_active",

            "warehouse",
            "department",
            "rack",
            "shelf",
            "quantity",
            "reserved_quantity",
            "reorder_level",
            "maximum_stock_level",
            "transaction_date",
            "remarks",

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
            "warehouse_stocks",
            "created_at",
            "updated_at",
        ]


# ===================================================
#                 Component Document
# ===================================================
class ComponentDocumentSerializer(serializers.ModelSerializer):

    component_name = serializers.CharField(
        source="component.component_name",
        read_only=True
    )

    class Meta:
        model = ComponentDocument

        fields = [
            "id",
            "component",
            "component_name",
            "document_name",
            "document_type",
            "document_file",
            "description",
            "uploaded_at",
        ]

        read_only_fields = [
            "id",
            "component_name",
            "uploaded_at",
        ]


# ===================================================
#              Component Stock Movement
# ===================================================
class ComponentStockMovementSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True
    )

    component_name = serializers.CharField(
        source="component.component_name",
        read_only=True
    )

    component_code = serializers.CharField(
        source="component.component_code",
        read_only=True
    )

    from_warehouse_name = serializers.CharField(
        source="from_warehouse.name",
        read_only=True
    )

    from_warehouse_code = serializers.CharField(
        source="from_warehouse.code",
        read_only=True
    )

    to_warehouse_name = serializers.CharField(
        source="to_warehouse.name",
        read_only=True
    )

    to_warehouse_code = serializers.CharField(
        source="to_warehouse.code",
        read_only=True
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


class ProductComponentUsageSerializer(serializers.Serializer):
    component = serializers.PrimaryKeyRelatedField(
        queryset=Component.objects.all()
    )
    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all()
    )
    quantity = serializers.IntegerField(min_value=1)