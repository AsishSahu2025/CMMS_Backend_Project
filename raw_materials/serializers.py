from rest_framework import serializers

from warehouses.models import Rack, Shelf, Warehouse, WarehouseDepartment

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
)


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

    unit_cost = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        min_value=0,
    )

    total_cost = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        read_only=True,
    )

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
            "unit_cost",
            "total_cost",
            "available_quantity",
            "reorder_level",
            "maximum_stock_level",
            "is_stock_low",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "total_cost",
            "available_quantity",
            "is_stock_low",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        quantity = attrs.get("quantity", 0)
        reserved_quantity = attrs.get("reserved_quantity", 0)
        reorder_level = attrs.get("reorder_level", 0)
        maximum_stock_level = attrs.get("maximum_stock_level", 0)

        if reserved_quantity > quantity:
            raise serializers.ValidationError(
                {
                    "reserved_quantity": "Reserved quantity cannot be greater than quantity."
                }
            )

        if maximum_stock_level and reorder_level > maximum_stock_level:
            raise serializers.ValidationError(
                {
                    "reorder_level": "Reorder level cannot be greater than maximum stock level."
                }
            )

        if self.instance:
            raw_material = attrs.get(
                "raw_material",
                self.instance.raw_material,
            )
            warehouse = attrs.get(
                "warehouse",
                self.instance.warehouse,
            )
        else:
            raw_material = attrs.get("raw_material")
            warehouse = attrs.get("warehouse")

        if raw_material and warehouse:
            if raw_material.company_id != warehouse.company_id:
                raise serializers.ValidationError(
                    {
                        "warehouse": "Raw material and warehouse must belong to the same company."
                    }
                )

            duplicate = RawMaterialWarehouseStock.objects.filter(
                raw_material=raw_material,
                warehouse=warehouse,
            )

            if self.instance:
                duplicate = duplicate.exclude(id=self.instance.id)

            if duplicate.exists():
                raise serializers.ValidationError(
                    {
                        "warehouse": "Stock for this raw material already exists in this warehouse."
                    }
                )

        return attrs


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
            "company",
            "created_at",
        ]


class RawMaterialSerializer(serializers.ModelSerializer):
    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        required=False,
        allow_null=True,
    )

    department = serializers.PrimaryKeyRelatedField(
        queryset=WarehouseDepartment.objects.all(),
        required=False,
        allow_null=True,
    )

    rack = serializers.PrimaryKeyRelatedField(
        queryset=Rack.objects.all(),
        required=False,
        allow_null=True,
    )

    shelf = serializers.PrimaryKeyRelatedField(
        queryset=Shelf.objects.all(),
        required=False,
        allow_null=True,
    )

    quantity = serializers.IntegerField(
        write_only=True,
        required=False,
        min_value=0,
    )

    reserved_quantity = serializers.IntegerField(
        write_only=True,
        required=False,
        min_value=0,
    )

    unit_cost = serializers.DecimalField(
        write_only=True,
        required=False,
        min_value=0,
        max_digits=12,
        decimal_places=2,
    )

    reorder_level = serializers.IntegerField(
        write_only=True,
        required=False,
        min_value=0,
    )

    maximum_stock_level = serializers.IntegerField(
        write_only=True,
        required=False,
        min_value=0,
    )

    remarks = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    warehouse_stocks = RawMaterialWarehouseStockSerializer(
        many=True,
        read_only=True,
    )

    stock_movements = RawMaterialStockMovementSerializer(
        many=True,
        read_only=True,
    )

    stock_quantity = serializers.IntegerField(read_only=True)
    reserved_stock_quantity = serializers.IntegerField(
        source="reserved_quantity",
        read_only=True,
    )
    available_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = RawMaterial
        fields = [
            "id",
            "company",
            "warehouse",
            "department",
            "rack",
            "shelf",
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
            "is_active",
            "quantity",
            "reserved_quantity",
            "unit_cost",
            "reorder_level",
            "maximum_stock_level",
            "remarks",
            "stock_quantity",
            "reserved_stock_quantity",
            "available_quantity",
            "warehouse_stocks",
            "stock_movements",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "code",
            "stock_quantity",
            "reserved_stock_quantity",
            "available_quantity",
            "warehouse_stocks",
            "stock_movements",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        if self.instance:
            quantity = attrs.get(
                "quantity",
                self.instance.quantity or 0,
            )
            reserved_quantity = attrs.get(
                "reserved_quantity",
                self.instance.reserved_quantity or 0,
            )
            reorder_level = attrs.get(
                "reorder_level",
                self.instance.reorder_level or 0,
            )
            maximum_stock_level = attrs.get(
                "maximum_stock_level",
                self.instance.maximum_stock_level or 0,
            )
        else:
            quantity = attrs.get("quantity", 0)
            reserved_quantity = attrs.get("reserved_quantity", 0)
            reorder_level = attrs.get("reorder_level", 0)
            maximum_stock_level = attrs.get("maximum_stock_level", 0)

        if reserved_quantity > quantity:
            raise serializers.ValidationError(
                {
                    "reserved_quantity": "Reserved quantity cannot be greater than quantity."
                }
            )

        if maximum_stock_level and reorder_level > maximum_stock_level:
            raise serializers.ValidationError(
                {
                    "reorder_level": "Reorder level cannot be greater than maximum stock level."
                }
            )

        warehouse = attrs.get(
            "warehouse",
            self.instance.warehouse if self.instance else None,
        )

        department = attrs.get(
            "department",
            self.instance.department if self.instance else None,
        )

        rack = attrs.get(
            "rack",
            self.instance.rack if self.instance else None,
        )

        shelf = attrs.get(
            "shelf",
            self.instance.shelf if self.instance else None,
        )

        if warehouse and department:
            if department.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {
                        "department": "Department does not belong to the selected warehouse."
                    }
                )

        if warehouse and rack:
            if rack.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {
                        "rack": "Rack does not belong to the selected warehouse."
                    }
                )

        if warehouse and shelf:
            if shelf.rack.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {
                        "shelf": "Shelf does not belong to the selected warehouse."
                    }
                )

        if department and rack:
            if rack.department_id != department.id:
                raise serializers.ValidationError(
                    {
                        "rack": "Rack does not belong to the selected department."
                    }
                )

        if rack and shelf:
            if shelf.rack_id != rack.id:
                raise serializers.ValidationError(
                    {
                        "shelf": "Shelf does not belong to the selected rack."
                    }
                )

        return attrs

class ProductRawMaterialUsageSerializer(serializers.Serializer):
    raw_material = serializers.PrimaryKeyRelatedField(
        queryset=RawMaterial.objects.all()
    )
    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all()
    )
    quantity = serializers.IntegerField(min_value=1)

    def validate(self, attrs):
        raw_material = attrs.get("raw_material")
        warehouse = attrs.get("warehouse")

        if raw_material.company_id != warehouse.company_id:
            raise serializers.ValidationError(
                {
                    "warehouse": "Raw material and warehouse must belong to the same company."
                }
            )

        stock_exists = RawMaterialWarehouseStock.objects.filter(
            raw_material=raw_material,
            warehouse=warehouse,
        ).exists()

        if not stock_exists:
            raise serializers.ValidationError(
                {
                    "warehouse": "No stock exists for this raw material in the selected warehouse."
                }
            )

        return attrs


class RawMaterialStockInSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True
    )

    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True
    )

    warehouse_name = serializers.CharField(source="to_warehouse.name", read_only=True)

    department = serializers.SerializerMethodField()
    department_name = serializers.SerializerMethodField()

    rack = serializers.SerializerMethodField()
    rack_name = serializers.SerializerMethodField()

    shelf = serializers.SerializerMethodField()
    shelf_name = serializers.SerializerMethodField()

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
            "to_warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "quantity",
            "remarks",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "company",
            "movement_type",
            "created_at",
        ]

    def validate(self, attrs):
        raw_material = attrs.get("raw_material")
        to_warehouse = attrs.get("to_warehouse")
        quantity = attrs.get("quantity")

        if raw_material and to_warehouse:
            if raw_material.company_id != to_warehouse.company_id:
                raise serializers.ValidationError(
                    {
                        "to_warehouse": "Raw material and warehouse must belong to the same company."
                    }
                )

        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError(
                {
                    "quantity": "Stock in quantity must be greater than zero."
                }
            )

        remarks = attrs.get("remarks")

        if remarks is not None and not str(remarks).strip():
            raise serializers.ValidationError(
                {
                    "remarks": "Remarks cannot be empty."
                }
            )

        return attrs

    def get_stock(self, obj):
        return (
            RawMaterialWarehouseStock.objects.select_related(
                "department",
                "rack",
                "shelf",
            )
            .filter(
                raw_material=obj.raw_material,
                warehouse=obj.to_warehouse,
            )
            .first()
        )

    def get_department(self, obj):
        stock = self.get_stock(obj)
        return stock.department_id if stock and stock.department else None

    def get_department_name(self, obj):
        stock = self.get_stock(obj)
        return stock.department.name if stock and stock.department else None

    def get_rack(self, obj):
        stock = self.get_stock(obj)
        return stock.rack_id if stock and stock.rack else None

    def get_rack_name(self, obj):
        stock = self.get_stock(obj)
        return stock.rack.name if stock and stock.rack else None

    def get_shelf(self, obj):
        stock = self.get_stock(obj)
        return stock.shelf_id if stock and stock.shelf else None

    def get_shelf_name(self, obj):
        stock = self.get_stock(obj)
        return stock.shelf.name if stock and stock.shelf else None


class RawMaterialStockOutSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True
    )

    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True
    )

    warehouse_name = serializers.CharField(source="from_warehouse.name", read_only=True)

    department = serializers.SerializerMethodField()
    department_name = serializers.SerializerMethodField()

    rack = serializers.SerializerMethodField()
    rack_name = serializers.SerializerMethodField()

    shelf = serializers.SerializerMethodField()
    shelf_name = serializers.SerializerMethodField()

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
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "quantity",
            "remarks",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "company",
            "movement_type",
            "created_at",
        ]

    def validate(self, attrs):
        raw_material = attrs.get("raw_material")
        from_warehouse = attrs.get("from_warehouse")
        quantity = attrs.get("quantity")

        if raw_material and from_warehouse:
            if raw_material.company_id != from_warehouse.company_id:
                raise serializers.ValidationError(
                    {
                        "from_warehouse": "Raw material and warehouse must belong to the same company."
                    }
                )

        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError(
                {
                    "quantity": "Stock out quantity must be greater than zero."
                }
            )

        if raw_material and from_warehouse and quantity is not None:
            stock = RawMaterialWarehouseStock.objects.filter(
                raw_material=raw_material,
                warehouse=from_warehouse,
            ).first()

            if not stock:
                raise serializers.ValidationError(
                    {
                        "from_warehouse": "No stock exists for this raw material in the selected warehouse."
                    }
                )

            available_quantity = stock.quantity - stock.reserved_quantity

            if quantity > available_quantity:
                raise serializers.ValidationError(
                    {
                        "quantity": "Stock out quantity cannot be greater than available quantity."
                    }
                )

        remarks = attrs.get("remarks")

        if remarks is not None and not str(remarks).strip():
            raise serializers.ValidationError(
                {
                    "remarks": "Remarks cannot be empty."
                }
            )

        return attrs

    def get_stock(self, obj):
        return (
            RawMaterialWarehouseStock.objects.select_related(
                "department",
                "rack",
                "shelf",
            )
            .filter(
                raw_material=obj.raw_material,
                warehouse=obj.from_warehouse,
            )
            .first()
        )

    def get_department(self, obj):
        stock = self.get_stock(obj)
        return stock.department_id if stock and stock.department else None

    def get_department_name(self, obj):
        stock = self.get_stock(obj)
        return stock.department.name if stock and stock.department else None

    def get_rack(self, obj):
        stock = self.get_stock(obj)
        return stock.rack_id if stock and stock.rack else None

    def get_rack_name(self, obj):
        stock = self.get_stock(obj)
        return stock.rack.name if stock and stock.rack else None

    def get_shelf(self, obj):
        stock = self.get_stock(obj)
        return stock.shelf_id if stock and stock.shelf else None

    def get_shelf_name(self, obj):
        stock = self.get_stock(obj)
        return stock.shelf.name if stock and stock.shelf else None
