from rest_framework import serializers

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
)


class RawMaterialSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    rack_name = serializers.CharField(source="rack.name", read_only=True)
    shelf_name = serializers.CharField(source="shelf.name", read_only=True)
    stock_quantity = serializers.IntegerField(read_only=True)
    reserved_quantity = serializers.IntegerField(read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = RawMaterial
        fields = [
            "id",
            "company",
            "company_name",
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "name",
            "code",
            "material_type",
            "grade",
            "specification",
            "manufacturer",
            "part_number",
            "supplier",
            "description",
            "unit",
            "storage_condition",
            "shelf_life",
            "batch_tracking",
            "expiry_tracking",
            "minimum_stock",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "code",
            "company_name",
            "warehouse_name",
            "department_name",
            "rack_name",
            "shelf_name",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "created_at",
            "updated_at",
        ]

    def validate_material_type(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Material type is required.")
        return value.strip()


class RawMaterialWarehouseStockSerializer(serializers.ModelSerializer):
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True
    )
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    rack_name = serializers.CharField(source="rack.name", read_only=True)
    shelf_name = serializers.CharField(source="shelf.name", read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)
    is_stock_low = serializers.BooleanField(read_only=True)

    class Meta:
        model = RawMaterialWarehouseStock
        fields = [
            "id",
            "raw_material",
            "raw_material_name",
            "raw_material_code",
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
            "raw_material_name",
            "raw_material_code",
            "warehouse_name",
            "department_name",
            "rack_name",
            "shelf_name",
            "available_quantity",
            "is_stock_low",
            "created_at",
            "updated_at",
        ]


class RawMaterialStockMovementSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True
    )
    from_warehouse_name = serializers.CharField(
        source="from_warehouse.name", read_only=True
    )
    to_warehouse_name = serializers.CharField(
        source="to_warehouse.name", read_only=True
    )

    class Meta:
        model = RawMaterialStockMovement
        fields = [
            "id",
            "company",
            "company_name",
            "raw_material",
            "raw_material_name",
            "raw_material_code",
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
            "raw_material_name",
            "raw_material_code",
            "from_warehouse_name",
            "to_warehouse_name",
            "created_at",
        ]
