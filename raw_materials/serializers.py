from rest_framework import serializers

from warehouses.models import Rack, Shelf, Warehouse, WarehouseDepartment

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
    RawMaterialDocument
)
from django.core.exceptions import ValidationError as DjangoValidationError


class RawMaterialWarehouseStockSerializer(serializers.ModelSerializer):
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True
    )
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    # rack_name = serializers.CharField(source="rack.name", read_only=True)
    # shelf_name = serializers.CharField(source="shelf.name", read_only=True)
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
            # "rack",
            # "rack_name",
            # "shelf",
            # "shelf_name",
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


# class RawMaterialStockMovementSerializer(serializers.ModelSerializer):
#     company_name = serializers.CharField(source="company.company_name", read_only=True)
#     raw_material_name = serializers.CharField(
#         source="raw_material.name", read_only=True
#     )
#     raw_material_code = serializers.CharField(
#         source="raw_material.code", read_only=True
#     )
#     from_warehouse_name = serializers.CharField(
#         source="from_warehouse.name", read_only=True
#     )
#     to_warehouse_name = serializers.CharField(
#         source="to_warehouse.name", read_only=True
#     )

#     class Meta:
#         model = RawMaterialStockMovement
#         fields = [
#             "id",
#             "company",
#             "company_name",
#             "raw_material",
#             "raw_material_name",
#             "raw_material_code",
#             "movement_type",
#             "from_warehouse",
#             "from_warehouse_name",
#             "to_warehouse",
#             "to_warehouse_name",
#             "quantity",
#             "remarks",
#             "created_at",
#         ]
#         read_only_fields = [
#             "id",
#             "company",
#             "created_at",
#         ]





from rest_framework import serializers

from .models import RawMaterialStockMovement


# class RawMaterialStockMovementSerializer(serializers.ModelSerializer):
#     supplier_name = serializers.CharField(
#         source="supplier.name",
#         read_only=True,
#         default=None,
#     )
#     from_warehouse_name = serializers.CharField(
#         source="from_warehouse.name",
#         read_only=True,
#         default=None,
#     )
#     to_warehouse_name = serializers.CharField(
#         source="to_warehouse.name",
#         read_only=True,
#         default=None,
#     )
#     raw_material_name = serializers.CharField(
#         source="raw_material.name",
#         read_only=True,
#     )

#     class Meta:
#         model = RawMaterialStockMovement
#         fields = [
#             "id",
#             "transaction_number",
#             "raw_material",
#             "raw_material_name",
#             "movement_type",
#             "status",
#             "supplier",
#             "supplier_name",
#             "from_warehouse",
#             "from_warehouse_name",
#             "to_warehouse",
#             "to_warehouse_name",
#             "po_number",
#             "invoice_number",
#             "batch_number",
#             "transaction_date",
#             "quantity",
#             "unit_cost",
#             "remarks",
#             "document",
#             "created_at",
#             "updated_at",
#         ]
#         read_only_fields = fields


from rest_framework import serializers
from .models import RawMaterialStockMovement


class RawMaterialStockMovementSerializer(serializers.ModelSerializer):
    raw_material_name = serializers.CharField(
        source="raw_material.name",
        read_only=True,
    )

    supplier_name = serializers.SerializerMethodField()
    from_warehouse_name = serializers.SerializerMethodField()
    to_warehouse_name = serializers.SerializerMethodField()

    class Meta:
        model = RawMaterialStockMovement
        fields = [
            "id",
            "transaction_number",
            "company",
            "raw_material",
            "raw_material_name",
            "movement_type",
            "status",
            "supplier",
            "supplier_name",
            "from_warehouse",
            "from_warehouse_name",
            "to_warehouse",
            "to_warehouse_name",
            "po_number",
            "invoice_number",
            "batch_number",
            "transaction_date",
            "quantity",
            "unit_cost",
            "remarks",
            "document",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_supplier_name(self, obj):
        return str(obj.supplier) if obj.supplier else None

    def get_from_warehouse_name(self, obj):
        return str(obj.from_warehouse) if obj.from_warehouse else None

    def get_to_warehouse_name(self, obj):
        return str(obj.to_warehouse) if obj.to_warehouse else None



# class RawMaterialSerializer(serializers.ModelSerializer):
#     warehouse = serializers.PrimaryKeyRelatedField(
#         queryset=Warehouse.objects.all(),
#         required=False,
#         allow_null=True,
#     )

#     department = serializers.PrimaryKeyRelatedField(
#         queryset=WarehouseDepartment.objects.all(),
#         required=False,
#         allow_null=True,
#     )

#     rack = serializers.PrimaryKeyRelatedField(
#         queryset=Rack.objects.all(),
#         required=False,
#         allow_null=True,
#     )

#     shelf = serializers.PrimaryKeyRelatedField(
#         queryset=Shelf.objects.all(),
#         required=False,
#         allow_null=True,
#     )

#     quantity = serializers.IntegerField(
#         write_only=True,
#         required=False,
#         min_value=0,
#     )

#     reserved_quantity = serializers.IntegerField(
#         write_only=True,
#         required=False,
#         min_value=0,
#     )

#     unit_cost = serializers.DecimalField(
#         write_only=True,
#         required=False,
#         min_value=0,
#         max_digits=12,
#         decimal_places=2,
#     )

#     reorder_level = serializers.IntegerField(
#         write_only=True,
#         required=False,
#         min_value=0,
#     )

#     maximum_stock_level = serializers.IntegerField(
#         write_only=True,
#         required=False,
#         min_value=0,
#     )

#     remarks = serializers.CharField(
#         write_only=True,
#         required=False,
#         allow_blank=True,
#         allow_null=True,
#     )

#     warehouse_stocks = RawMaterialWarehouseStockSerializer(
#         many=True,
#         read_only=True,
#     )

#     stock_movements = RawMaterialStockMovementSerializer(
#         many=True,
#         read_only=True,
#     )

#     stock_quantity = serializers.IntegerField(read_only=True)

#     reserved_stock_quantity = serializers.IntegerField(
#         source="reserved_quantity",
#         read_only=True,
#     )

#     available_quantity = serializers.IntegerField(read_only=True)

#     class Meta:
#         model = RawMaterial
#         fields = [
#             "id",
#             "company",
#             "warehouse",
#             "department",
#             "rack",
#             "shelf",
#             "name",
#             "code",
#             "material_type",
#             "grade",
#             "specification",
#             "manufacturer",
#             "part_number",
#             "supplier",
#             "description",
#             "unit",
#             "storage_condition",
#             "shelf_life",
#             "batch_tracking",
#             "expiry_tracking",
#             "minimum_stock",
#             "is_active",
#             "quantity",
#             "reserved_quantity",
#             "unit_cost",
#             "reorder_level",
#             "maximum_stock_level",
#             "remarks",
#             "stock_quantity",
#             "reserved_stock_quantity",
#             "available_quantity",
#             "warehouse_stocks",
#             "stock_movements",
#             "created_at",
#             "updated_at",
#         ]

#         read_only_fields = [
#             "id",
#             "company",
#             "code",
#             "stock_quantity",
#             "reserved_stock_quantity",
#             "available_quantity",
#             "warehouse_stocks",
#             "stock_movements",
#             "created_at",
#             "updated_at",
#         ]

#     def validate(self, attrs):
#         instance = self.instance

#         warehouse = attrs.get(
#             "warehouse",
#             getattr(instance, "warehouse", None) if instance else None,
#         )

#         department = attrs.get(
#             "department",
#             getattr(instance, "department", None) if instance else None,
#         )

#         rack = attrs.get(
#             "rack",
#             getattr(instance, "rack", None) if instance else None,
#         )

#         shelf = attrs.get(
#             "shelf",
#             getattr(instance, "shelf", None) if instance else None,
#         )

#         quantity = attrs.get("quantity")
#         reserved_quantity = attrs.get("reserved_quantity")
#         reorder_level = attrs.get("reorder_level")
#         maximum_stock_level = attrs.get("maximum_stock_level")

#         unit_cost = attrs.get("unit_cost")

#         stock = None

#         if instance and warehouse:
#             stock = RawMaterialWarehouseStock.objects.filter(
#                 raw_material=instance,
#                 warehouse=warehouse,
#             ).first()

#         if stock:
#             if quantity is None:
#                 quantity = stock.quantity

#             if reserved_quantity is None:
#                 reserved_quantity = stock.reserved_quantity

#             if reorder_level is None:
#                 reorder_level = stock.reorder_level

#             if maximum_stock_level is None:
#                 maximum_stock_level = stock.maximum_stock_level

#         if quantity is not None and reserved_quantity is not None:
#             if reserved_quantity > quantity:
#                 raise serializers.ValidationError({
#                     "reserved_quantity": (
#                         "Reserved quantity cannot be greater than quantity."
#                     )
#                 })

#         if (
#             reorder_level is not None
#             and maximum_stock_level is not None
#             and maximum_stock_level > 0
#             and reorder_level > maximum_stock_level
#         ):
#             raise serializers.ValidationError({
#                 "reorder_level": (
#                     "Reorder level cannot be greater than maximum stock level."
#                 )
#             })

#         if warehouse and department:
#             if department.warehouse_id != warehouse.id:
#                 raise serializers.ValidationError({
#                     "department": (
#                         "Department does not belong to the selected warehouse."
#                     )
#                 })

#         if warehouse and rack:
#             if rack.warehouse_id != warehouse.id:
#                 raise serializers.ValidationError({
#                     "rack": (
#                         "Rack does not belong to the selected warehouse."
#                     )
#                 })

#         if warehouse and shelf:
#             if shelf.rack.warehouse_id != warehouse.id:
#                 raise serializers.ValidationError({
#                     "shelf": (
#                         "Shelf does not belong to the selected warehouse."
#                     )
#                 })

#         if department and rack:
#             if rack.department_id != department.id:
#                 raise serializers.ValidationError({
#                     "rack": (
#                         "Rack does not belong to the selected department."
#                     )
#                 })

#         if rack and shelf:
#             if shelf.rack_id != rack.id:
#                 raise serializers.ValidationError({
#                     "shelf": (
#                         "Shelf does not belong to the selected rack."
#                     )
#                 })

#         if warehouse and instance:
#             if instance.company_id != warehouse.company_id:
#                 raise serializers.ValidationError({
#                     "warehouse": (
#                         "Raw material and warehouse must belong to the same company."
#                     )
#                 })

#         if department and department.warehouse_id:
#             if warehouse and department.warehouse_id != warehouse.id:
#                 raise serializers.ValidationError({
#                     "department": (
#                         "Department does not belong to the selected warehouse."
#                     )
#                 })

#         if rack and rack.warehouse_id:
#             if warehouse and rack.warehouse_id != warehouse.id:
#                 raise serializers.ValidationError({
#                     "rack": (
#                         "Rack does not belong to the selected warehouse."
#                     )
#                 })

#         return attrs

#     def create(self, validated_data):
#         warehouse = validated_data.pop("warehouse", None)
#         department = validated_data.pop("department", None)
#         rack = validated_data.pop("rack", None)
#         shelf = validated_data.pop("shelf", None)

#         quantity = validated_data.pop("quantity", 0)
#         reserved_quantity = validated_data.pop("reserved_quantity", 0)
#         unit_cost = validated_data.pop("unit_cost", 0)
#         reorder_level = validated_data.pop("reorder_level", 0)
#         maximum_stock_level = validated_data.pop("maximum_stock_level", 0)
#         validated_data.pop("remarks", None)

#         raw_material = super().create(validated_data)

#         if warehouse:
#             RawMaterialWarehouseStock.objects.create(
#                 raw_material=raw_material,
#                 warehouse=warehouse,
#                 department=department,
#                 rack=rack,
#                 shelf=shelf,
#                 quantity=quantity,
#                 reserved_quantity=reserved_quantity,
#                 unit_cost=unit_cost,
#                 reorder_level=reorder_level,
#                 maximum_stock_level=maximum_stock_level,
#             )

#         return raw_material

#     def update(self, instance, validated_data):
#         warehouse = validated_data.pop(
#             "warehouse",
#             None,
#         )

#         department = validated_data.pop("department", None)
#         rack = validated_data.pop("rack", None)
#         shelf = validated_data.pop("shelf", None)

#         quantity = validated_data.pop("quantity", None)
#         reserved_quantity = validated_data.pop("reserved_quantity", None)
#         unit_cost = validated_data.pop("unit_cost", None)
#         reorder_level = validated_data.pop("reorder_level", None)
#         maximum_stock_level = validated_data.pop("maximum_stock_level", None)
#         validated_data.pop("remarks", None)

#         instance = super().update(instance, validated_data)

#         if warehouse is None:
#             stock = None
#         else:
#             stock = RawMaterialWarehouseStock.objects.filter(
#                 raw_material=instance,
#                 warehouse=warehouse,
#             ).first()

#         if stock:
#             if department is not None:
#                 stock.department = department

#             if rack is not None:
#                 stock.rack = rack

#             if shelf is not None:
#                 stock.shelf = shelf

#             if quantity is not None:
#                 stock.quantity = quantity

#             if reserved_quantity is not None:
#                 stock.reserved_quantity = reserved_quantity

#             if unit_cost is not None:
#                 stock.unit_cost = unit_cost

#             if reorder_level is not None:
#                 stock.reorder_level = reorder_level

#             if maximum_stock_level is not None:
#                 stock.maximum_stock_level = maximum_stock_level

#             stock.save()

#         elif warehouse and any(
#             value is not None
#             for value in [
#                 quantity,
#                 reserved_quantity,
#                 unit_cost,
#                 reorder_level,
#                 maximum_stock_level,
#             ]
#         ):
#             RawMaterialWarehouseStock.objects.create(
#                 raw_material=instance,
#                 warehouse=warehouse,
#                 department=department,
#                 rack=rack,
#                 shelf=shelf,
#                 quantity=quantity if quantity is not None else 0,
#                 reserved_quantity=(
#                     reserved_quantity if reserved_quantity is not None else 0
#                 ),
#                 unit_cost=unit_cost if unit_cost is not None else 0,
#                 reorder_level=reorder_level if reorder_level is not None else 0,
#                 maximum_stock_level=(
#                     maximum_stock_level
#                     if maximum_stock_level is not None
#                     else 0
#                 ),
#             )

#         return instance



class RawMaterialDocumentSerializer(serializers.ModelSerializer):
    document_url = serializers.SerializerMethodField()

    class Meta:
        model = RawMaterialDocument
        fields = [
            "id",
            "raw_material",
            "document_type",
            "document",
            "document_url",
            "title",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "raw_material",
            "document_url",
            "created_at",
            "updated_at",
        ]

    def get_document_url(self, obj):
        if not obj.document:
            return None

        request = self.context.get("request")
        url = obj.document.url

        return request.build_absolute_uri(url) if request else url



from rest_framework import serializers

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialUnit,
    Warehouse,
    WarehouseDepartment,
    Rack,
    Shelf,
)


class RawMaterialSerializer(serializers.ModelSerializer):
    # Request-only fields. These are not fields on RawMaterial.
    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    department = serializers.PrimaryKeyRelatedField(
        queryset=WarehouseDepartment.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    rack = serializers.PrimaryKeyRelatedField(
        queryset=Rack.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    shelf = serializers.PrimaryKeyRelatedField(
        queryset=Shelf.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    quantity = serializers.IntegerField(
        required=False, min_value=0, write_only=True
    )
    reserved_quantity = serializers.IntegerField(
        required=False, min_value=0, write_only=True
    )
    unit_cost = serializers.DecimalField(
        required=False,
        min_value=0,
        max_digits=12,
        decimal_places=2,
        write_only=True,
    )
    reorder_level = serializers.IntegerField(
        required=False, min_value=0, write_only=True
    )
    maximum_stock_level = serializers.IntegerField(
        required=False, min_value=0, write_only=True
    )

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    photo = serializers.ImageField(
        required=False,
        allow_null=True,
    )

    warehouse_stocks = RawMaterialWarehouseStockSerializer(
        many=True, read_only=True
    )
    stock_movements = RawMaterialStockMovementSerializer(
        many=True, read_only=True
    )
    documents = RawMaterialDocumentSerializer(
        many=True,
        read_only=True,
    )

    stock_quantity = serializers.IntegerField(read_only=True)
    reserved_stock_quantity = serializers.IntegerField(read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = RawMaterial
        fields = [
            "id",
            "company",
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
            "warehouse",
            "department",
            "rack",
            "shelf",
            "quantity",
            "reserved_quantity",
            "unit_cost",
            "reorder_level",
            "maximum_stock_level",
            "remarks",
            "photo",
            "stock_quantity",
            "reserved_stock_quantity",
            "available_quantity",
            "warehouse_stocks",
            "stock_movements",
            "documents",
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
        request = self.context.get("request")
        instance = self.instance

        warehouse = attrs.get("warehouse")
        department = attrs.get("department")
        rack = attrs.get("rack")
        shelf = attrs.get("shelf")

        # Use the existing project's company ownership convention.
        company = (
            instance.company
            if instance
            else getattr(request, "user", None)
        )

        if warehouse:
            if warehouse.company_id != getattr(company, "id", None):
                raise serializers.ValidationError({
                    "warehouse": "Warehouse does not belong to your company."
                })

        if department:
            if not warehouse:
                raise serializers.ValidationError({
                    "department": "Warehouse is required with department."
                })
            if department.warehouse_id != warehouse.id:
                raise serializers.ValidationError({
                    "department": "Department does not belong to the selected warehouse."
                })

        if rack:
            if not warehouse:
                raise serializers.ValidationError({
                    "rack": "Warehouse is required with rack."
                })
            if rack.warehouse_id != warehouse.id:
                raise serializers.ValidationError({
                    "rack": "Rack does not belong to the selected warehouse."
                })

        if shelf:
            if not rack:
                raise serializers.ValidationError({
                    "shelf": "Rack is required with shelf."
                })
            if shelf.rack_id != rack.id:
                raise serializers.ValidationError({
                    "shelf": "Shelf does not belong to the selected rack."
                })

        quantity = attrs.get("quantity")
        reserved = attrs.get("reserved_quantity")

        if instance and warehouse:
            stock = RawMaterialWarehouseStock.objects.filter(
                raw_material=instance,
                warehouse=warehouse,
            ).first()

            if stock:
                quantity = (
                    quantity if quantity is not None else stock.quantity
                )
                reserved = (
                    reserved
                    if reserved is not None
                    else stock.reserved_quantity
                )

        if quantity is not None and reserved is not None:
            if reserved > quantity:
                raise serializers.ValidationError({
                    "reserved_quantity":
                        "Reserved quantity cannot be greater than quantity."
                })

        reorder = attrs.get("reorder_level")
        maximum = attrs.get("maximum_stock_level")

        if (
            reorder is not None
            and maximum is not None
            and maximum > 0
            and reorder > maximum
        ):
            raise serializers.ValidationError({
                "reorder_level":
                    "Reorder level cannot be greater than maximum stock level."
            })

        return attrs

    def create(self, validated_data):
        # These values belong to stock/individual-unit records,
        # not to the RawMaterial master.
        for field in (
            "warehouse", "department", "rack", "shelf",
            "quantity", "reserved_quantity", "unit_cost",
            "reorder_level", "maximum_stock_level",
        ):
            validated_data.pop(field, None)

        try:
            return super().create(validated_data)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                getattr(exc, "message_dict", {"detail": exc.messages})
            )

    def update(self, instance, validated_data):
        # Stock and location fields are handled by the detail API.
        for field in (
            "warehouse", "department", "rack", "shelf",
            "quantity", "reserved_quantity", "unit_cost",
            "reorder_level", "maximum_stock_level",
        ):
            validated_data.pop(field, None)

        return super().update(instance, validated_data)





# class RawMaterialSerializer(serializers.ModelSerializer):
#     stock_quantity = serializers.IntegerField(read_only=True)
#     reserved_stock_quantity = serializers.IntegerField(
#         source="reserved_quantity",
#         read_only=True,
#     )
#     available_quantity = serializers.IntegerField(read_only=True)

#     warehouse_stocks = RawMaterialWarehouseStockSerializer(
#         many=True,
#         read_only=True,
#     )
#     stock_movements = RawMaterialStockMovementSerializer(
#         many=True,
#         read_only=True,
#     )

#     class Meta:
#         model = RawMaterial
#         fields = [
#             "id",
#             "company",
#             "name",
#             "code",
#             "material_type",
#             "grade",
#             "specification",
#             "manufacturer",
#             "part_number",
#             "supplier",
#             "description",
#             "unit",
#             "storage_condition",
#             "shelf_life",
#             "batch_tracking",
#             "expiry_tracking",
#             "minimum_stock",
#             "is_active",
#             "stock_quantity",
#             "reserved_stock_quantity",
#             "available_quantity",
#             "warehouse_stocks",
#             "stock_movements",
#             "created_at",
#             "updated_at",
#         ]
#         read_only_fields = [
#             "id",
#             "company",
#             "code",
#             "stock_quantity",
#             "reserved_stock_quantity",
#             "available_quantity",
#             "warehouse_stocks",
#             "stock_movements",
#             "created_at",
#             "updated_at",
#         ]

#     def validate_name(self, value):
#         value = value.strip()

#         if not value:
#             raise serializers.ValidationError(
#                 "Raw material name is required."
#             )

#         request = self.context.get("request")
#         if not request:
#             return value

#         queryset = RawMaterial.objects.filter(
#             company=request.user,
#             name__iexact=value,
#         )

#         if self.instance:
#             queryset = queryset.exclude(pk=self.instance.pk)

#         # Archived names still conflict with the database's unique
#         # constraint on (company, name).
#         if queryset.exists():
#             raise serializers.ValidationError(
#                 "A raw material with this name already exists."
#             )

#         return value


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


# class RawMaterialStockInSerializer(serializers.ModelSerializer):
#     company_name = serializers.CharField(source="company.company_name", read_only=True)

#     raw_material_name = serializers.CharField(
#         source="raw_material.name", read_only=True
#     )

#     raw_material_code = serializers.CharField(
#         source="raw_material.code", read_only=True
#     )

#     warehouse_name = serializers.CharField(source="to_warehouse.name", read_only=True)

#     department = serializers.SerializerMethodField()
#     department_name = serializers.SerializerMethodField()

#     rack = serializers.SerializerMethodField()
#     rack_name = serializers.SerializerMethodField()

#     shelf = serializers.SerializerMethodField()
#     shelf_name = serializers.SerializerMethodField()

#     class Meta:
#         model = RawMaterialStockMovement
#         fields = [
#             "id",
#             "company",
#             "company_name",
#             "raw_material",
#             "raw_material_name",
#             "raw_material_code",
#             "movement_type",
#             "to_warehouse",
#             "warehouse_name",
#             "department",
#             "department_name",
#             "rack",
#             "rack_name",
#             "shelf",
#             "shelf_name",
#             "quantity",
#             "remarks",
#             "created_at",
#         ]

#         read_only_fields = [
#             "id",
#             "company",
#             "movement_type",
#             "created_at",
#         ]

#     def validate(self, attrs):
#         raw_material = attrs.get("raw_material")
#         to_warehouse = attrs.get("to_warehouse")
#         quantity = attrs.get("quantity")

#         if raw_material and to_warehouse:
#             if raw_material.company_id != to_warehouse.company_id:
#                 raise serializers.ValidationError(
#                     {
#                         "to_warehouse": "Raw material and warehouse must belong to the same company."
#                     }
#                 )

#         if quantity is not None and quantity <= 0:
#             raise serializers.ValidationError(
#                 {
#                     "quantity": "Stock in quantity must be greater than zero."
#                 }
#             )

#         remarks = attrs.get("remarks")

#         if remarks is not None and not str(remarks).strip():
#             raise serializers.ValidationError(
#                 {
#                     "remarks": "Remarks cannot be empty."
#                 }
#             )

#         return attrs

#     def get_stock(self, obj):
#         return (
#             RawMaterialWarehouseStock.objects.select_related(
#                 "department",
#                 "rack",
#                 "shelf",
#             )
#             .filter(
#                 raw_material=obj.raw_material,
#                 warehouse=obj.to_warehouse,
#             )
#             .first()
#         )

#     def get_department(self, obj):
#         stock = self.get_stock(obj)
#         return stock.department_id if stock and stock.department else None

#     def get_department_name(self, obj):
#         stock = self.get_stock(obj)
#         return stock.department.name if stock and stock.department else None

#     def get_rack(self, obj):
#         stock = self.get_stock(obj)
#         return stock.rack_id if stock and stock.rack else None

#     def get_rack_name(self, obj):
#         stock = self.get_stock(obj)
#         return stock.rack.name if stock and stock.rack else None

#     def get_shelf(self, obj):
#         stock = self.get_stock(obj)
#         return stock.shelf_id if stock and stock.shelf else None

#     def get_shelf_name(self, obj):
#         stock = self.get_stock(obj)
#         return stock.shelf.name if stock and stock.shelf else None




from rest_framework import serializers
from .models import RawMaterialUnit


class RawMaterialMovementUnitSerializer(serializers.ModelSerializer):
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True
    )

    warehouse_id = serializers.SerializerMethodField()
    warehouse_name = serializers.SerializerMethodField()
    department_id = serializers.SerializerMethodField()
    department_name = serializers.SerializerMethodField()

    rack_name = serializers.CharField(
        source="rack.name", read_only=True, allow_null=True
    )
    shelf_name = serializers.CharField(
        source="shelf.name", read_only=True, allow_null=True
    )

    class Meta:
        model = RawMaterialUnit
        fields = [
            "id",
            "unit_code",
            "raw_material",
            "raw_material_name",
            "raw_material_code",
            "warehouse_id",
            "warehouse_name",
            "department_id",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "quantity",
            "quantity_unit",
            "unit_cost",
            "status",
        ]

    def get_warehouse_id(self, obj):
        if obj.warehouse_stock_id:
            return obj.warehouse_stock.warehouse_id
        return None

    def get_warehouse_name(self, obj):
        if obj.warehouse_stock_id:
            return obj.warehouse_stock.warehouse.name
        return None

    def get_department_id(self, obj):
        if obj.warehouse_stock_id:
            return obj.warehouse_stock.department_id
        return None

    def get_department_name(self, obj):
        if obj.warehouse_stock_id and obj.warehouse_stock.department_id:
            return obj.warehouse_stock.department.name
        return None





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





from rest_framework import serializers


class RawMaterialUnitSerializer(serializers.ModelSerializer):
    raw_material_name = serializers.CharField(
        source="raw_material.name",
        read_only=True,
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code",
        read_only=True,
    )
    warehouse_id = serializers.IntegerField(
        source="warehouse_stock.warehouse_id",
        read_only=True,
        allow_null=True,
    )
    warehouse_name = serializers.CharField(
        source="warehouse_stock.warehouse.name",
        read_only=True,
        allow_null=True,
    )
    department_name = serializers.CharField(
        source="warehouse_stock.department.name",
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
    receipt_number = serializers.CharField(
        source="receipt.receipt_number",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = RawMaterialUnit
        fields = [
            "id",
            "unit_code",
            "raw_material",
            "raw_material_name",
            "raw_material_code",
            "warehouse_stock",
            "warehouse_id",
            "warehouse_name",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "quantity",
            "quantity_unit",
            "unit_cost",
            "status",
            "receipt",
            "receipt_number",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "unit_code",
            "created_at",
            "updated_at",
        ]





from rest_framework import serializers


class GoodsReceiptRequestSerializer(serializers.Serializer):
    supplier_id = serializers.IntegerField(min_value=1)

    po_number = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
    )
    invoice_number = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
    )
    batch_number = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
    )

    transaction_date = serializers.DateField()

    quantity = serializers.IntegerField(min_value=1)
    unit = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=50,
    )
    unit_cost = serializers.DecimalField(
        required=False,
        min_value=0,
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    department_id = serializers.IntegerField(
        required=False,
        min_value=1,
        allow_null=True,
    )
    
    rack_id = serializers.IntegerField(
        required=False,
        min_value=1,
        allow_null=True,
    )
    shelf_id = serializers.IntegerField(
        required=False,
        min_value=1,
        allow_null=True,
    )
    bin_id = serializers.IntegerField(
        required=False,
        min_value=1,
        allow_null=True,
    )

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )




from rest_framework import serializers
from .models import RawMaterialStockMovement


class RawMaterialStockMovementDetailSerializer(serializers.ModelSerializer):
    raw_material_name = serializers.CharField(
        source="raw_material.name",
        read_only=True,
    )
    from_warehouse_name = serializers.CharField(
        source="from_warehouse.name",
        read_only=True,
        allow_null=True,
    )
    to_warehouse_name = serializers.CharField(
        source="to_warehouse.name",
        read_only=True,
        allow_null=True,
    )
    supplier_name = serializers.CharField(
        source="supplier.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = RawMaterialStockMovement
        fields = [
            "id",
            "transaction_number",
            "movement_type",
            "status",
            "raw_material",
            "raw_material_name",
            "quantity",
            "unit_cost",
            "supplier",
            "supplier_name",
            "from_warehouse",
            "from_warehouse_name",
            "to_warehouse",
            "to_warehouse_name",
            "po_number",
            "invoice_number",
            "batch_number",
            "transaction_date",
            "remarks",
            "created_at",
            "updated_at",
        ]




from rest_framework import serializers


from rest_framework import serializers


# class RawMaterialInternalTransferSerializer(serializers.Serializer):
#     raw_material = serializers.IntegerField()
#     from_warehouse = serializers.IntegerField()
#     to_warehouse = serializers.IntegerField()
#     quantity = serializers.IntegerField(min_value=1)
#     transaction_date = serializers.DateField(required=False)
#     remarks = serializers.CharField(
#         required=False,
#         allow_blank=True,
#         allow_null=True,
#     )

#     def validate(self, attrs):
#         if attrs["from_warehouse"] == attrs["to_warehouse"]:
#             raise serializers.ValidationError({
#                 "to_warehouse": (
#                     "Source and destination warehouses must be different."
#                 )
#             })

#         return attrs


from rest_framework import serializers


# class RawMaterialInternalTransferSerializer(serializers.Serializer):
#     raw_material = serializers.IntegerField()
#     from_warehouse = serializers.IntegerField()
#     to_warehouse = serializers.IntegerField()

#     quantity = serializers.IntegerField(
#         min_value=1,
#         required=False,
#     )
#     unit_ids = serializers.ListField(
#         child=serializers.IntegerField(min_value=1),
#         required=False,
#         allow_empty=False,
#     )

#     # Optional fields for the extended Warehouse Transaction screen.
#     transfer_reference = serializers.CharField(
#         required=False,
#         allow_blank=True,
#         allow_null=True,
#     )
#     from_department = serializers.IntegerField(required=False)
#     to_department = serializers.IntegerField(required=False)
#     from_rack = serializers.IntegerField(required=False, allow_null=True)
#     from_shelf = serializers.IntegerField(required=False, allow_null=True)
#     to_rack = serializers.IntegerField(required=False, allow_null=True)
#     to_shelf = serializers.IntegerField(required=False, allow_null=True)

#     transaction_date = serializers.DateField(required=False,allow_null=True)
#     remarks = serializers.CharField(
#         required=False,
#         allow_blank=True,
#         allow_null=True,
#     )

#     def validate(self, attrs):
#         has_quantity = "quantity" in attrs
#         has_unit_ids = "unit_ids" in attrs

#         if has_quantity == has_unit_ids:
#             raise serializers.ValidationError(
#                 "Provide either quantity or unit_ids, but not both."
#             )

#         if attrs["from_warehouse"] == attrs["to_warehouse"]:
#             raise serializers.ValidationError({
#                 "to_warehouse": (
#                     "Source and destination warehouses must be different."
#                 )
#             })

#         if has_unit_ids and len(attrs["unit_ids"]) != len(
#             set(attrs["unit_ids"])
#         ):
#             raise serializers.ValidationError({
#                 "unit_ids": "Duplicate unit IDs are not allowed."
#             })

#         return attrs




class RawMaterialInternalTransferSerializer(serializers.Serializer):
    raw_material = serializers.IntegerField()
    from_warehouse = serializers.IntegerField()
    to_warehouse = serializers.IntegerField()

    quantity = serializers.IntegerField(
        min_value=1,
        required=False,
    )

    unit_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        allow_empty=False,
    )

    # Optional fields for backward compatibility.
    transfer_reference = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    from_department = serializers.IntegerField(required=False)
    to_department = serializers.IntegerField(required=False)

    from_rack = serializers.IntegerField(
        required=False,
        allow_null=True,
    )
    from_shelf = serializers.IntegerField(
        required=False,
        allow_null=True,
    )
    to_rack = serializers.IntegerField(
        required=False,
        allow_null=True,
    )
    to_shelf = serializers.IntegerField(
        required=False,
        allow_null=True,
    )

    transaction_date = serializers.DateField(
        required=False,
        allow_null=True,
        input_formats=["%m/%d/%Y","%Y-%m-%d"],
    )

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    def validate(self, attrs):
        has_quantity = "quantity" in attrs
        has_unit_ids = "unit_ids" in attrs

        if has_quantity == has_unit_ids:
            raise serializers.ValidationError(
                "Provide either quantity or unit_ids, but not both."
            )

        if attrs["from_warehouse"] == attrs["to_warehouse"]:
            raise serializers.ValidationError({
                "to_warehouse": (
                    "Source and destination warehouses must be different."
                )
            })

        if has_unit_ids and len(attrs["unit_ids"]) != len(
            set(attrs["unit_ids"])
        ):
            raise serializers.ValidationError({
                "unit_ids": "Duplicate unit IDs are not allowed."
            })

        return attrs






from rest_framework import serializers


class RawMaterialStockOutSerializer(serializers.Serializer):
    raw_material = serializers.IntegerField()
    unit_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
    )
    transaction_date = serializers.DateField(required=False)
    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    def validate(self, attrs):
        unit_ids = attrs["unit_ids"]

        if len(unit_ids) != len(set(unit_ids)):
            raise serializers.ValidationError({
                "unit_ids": "Duplicate unit IDs are not allowed."
            })

        return attrs