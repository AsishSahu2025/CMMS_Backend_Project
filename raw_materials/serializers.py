from django.db import transaction

from rest_framework import serializers

from warehouses.models import Warehouse

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
)


class RawMaterialCreateSerializer(serializers.ModelSerializer):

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

        model = RawMaterial

        fields = "__all__"

        read_only_fields = [
            "id",
            "company",
            "available_quantity",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        company = self.context["request"].user

        warehouse = attrs.get("warehouse")
        department = attrs.get("department")
        rack = attrs.get("rack")
        shelf = attrs.get("shelf")

        stock_quantity = attrs.get(
            "stock_quantity",
            0,
        )

        reserved_quantity = attrs.get(
            "reserved_quantity",
            0,
        )

        # =====================================================
        # Warehouse Validation
        # =====================================================

        if warehouse:

            if warehouse.company_id != company.id:

                raise serializers.ValidationError({"warehouse": "Invalid warehouse."})

        # =====================================================
        # Department Validation
        # =====================================================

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

        # =====================================================
        # Rack Validation
        # =====================================================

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

        # =====================================================
        # Shelf Validation
        # =====================================================

        if shelf:

            if not rack:

                raise serializers.ValidationError(
                    {"shelf": ("Rack is required when " "shelf is selected.")}
                )

            if shelf.rack_id != rack.id:

                raise serializers.ValidationError(
                    {"shelf": ("Shelf must belong to " "the selected rack.")}
                )

        # =====================================================
        # Stock Validation
        # =====================================================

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

        return attrs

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

        raw_material = RawMaterial.objects.create(
            company=company,
            **validated_data,
        )

        # =====================================================
        # Create Initial Warehouse Stock
        # =====================================================

        if raw_material.warehouse:

            RawMaterialWarehouseStock.objects.create(
                raw_material=raw_material,
                warehouse=raw_material.warehouse,
                department=raw_material.department,
                rack=raw_material.rack,
                shelf=raw_material.shelf,
                quantity=stock_quantity,
                reserved_quantity=reserved_quantity,
            )

        return raw_material


class RawMaterialUpdateSerializer(serializers.ModelSerializer):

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

        model = RawMaterial

        fields = (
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
            "description",
            "unit",
            "minimum_stock",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "is_active",
        )

        read_only_fields = (
            "warehouse_name",
            "department_name",
            "rack_name",
            "shelf_name",
            "available_quantity",
        )

    def validate_name(self, value):

        company = self.instance.company

        if (
            RawMaterial.objects.filter(
                company=company,
                name__iexact=value,
            )
            .exclude(id=self.instance.id)
            .exists()
        ):

            raise serializers.ValidationError(
                "Raw material with this name already exists."
            )

        return value

    def validate_code(self, value):

        if not value:
            return value

        company = self.instance.company

        if (
            RawMaterial.objects.filter(
                company=company,
                code__iexact=value,
            )
            .exclude(id=self.instance.id)
            .exists()
        ):

            raise serializers.ValidationError(
                "Raw material with this code already exists."
            )

        return value

    def validate(self, attrs):

        warehouse = attrs.get(
            "warehouse",
            self.instance.warehouse,
        )

        department = attrs.get(
            "department",
            self.instance.department,
        )

        rack = attrs.get(
            "rack",
            self.instance.rack,
        )

        shelf = attrs.get(
            "shelf",
            self.instance.shelf,
        )

        company = self.instance.company

        stock_quantity = attrs.get(
            "stock_quantity",
            self.instance.stock_quantity,
        )

        reserved_quantity = attrs.get(
            "reserved_quantity",
            self.instance.reserved_quantity,
        )

        # =====================================================
        # Warehouse Validation
        # =====================================================

        if warehouse:

            if warehouse.company_id != company.id:

                raise serializers.ValidationError(
                    {"warehouse": ("Warehouse does not belong " "to your company.")}
                )

        # =====================================================
        # Department Validation
        # =====================================================

        if department:

            if not warehouse:

                raise serializers.ValidationError(
                    {
                        "warehouse": (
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

        # =====================================================
        # Rack Validation
        # =====================================================

        if rack:

            if not warehouse:

                raise serializers.ValidationError(
                    {"warehouse": ("Warehouse is required when " "rack is selected.")}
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

        # =====================================================
        # Shelf Validation
        # =====================================================

        if shelf:

            if not rack:

                raise serializers.ValidationError(
                    {"rack": ("Rack is required when " "shelf is selected.")}
                )

            if shelf.rack_id != rack.id:

                raise serializers.ValidationError(
                    {"shelf": ("Shelf must belong to " "the selected rack.")}
                )

        # =====================================================
        # Stock Validation
        # =====================================================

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

        return attrs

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

        instance = super().update(
            instance,
            validated_data,
        )

        # =====================================================
        # Update Warehouse Stock
        # =====================================================

        if instance.warehouse:

            stock, created = RawMaterialWarehouseStock.objects.get_or_create(
                raw_material=instance,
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

        return instance


class RawMaterialListSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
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

    stock_quantity = serializers.SerializerMethodField()

    reserved_quantity = serializers.SerializerMethodField()

    available_quantity = serializers.SerializerMethodField()

    class Meta:

        model = RawMaterial

        fields = (
            "id",
            "company_name",
            # Location
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            # Raw Material Information
            "name",
            "code",
            "description",
            "unit",
            "minimum_stock",
            # Inventory
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "is_active",
            "created_at",
            "updated_at",
        )

    def get_stock_quantity(self, obj):

        return obj.stock_quantity

    def get_reserved_quantity(self, obj):

        return obj.reserved_quantity

    def get_available_quantity(self, obj):

        return obj.available_quantity


class RawMaterialDetailSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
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

    stock_quantity = serializers.SerializerMethodField()

    reserved_quantity = serializers.SerializerMethodField()

    available_quantity = serializers.SerializerMethodField()

    class Meta:

        model = RawMaterial

        fields = (
            "id",
            "company_name",
            # Location
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            # Raw Material Information
            "name",
            "code",
            "description",
            "unit",
            "minimum_stock",
            # Inventory
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "is_active",
            "created_at",
            "updated_at",
        )

    def get_stock_quantity(self, obj):

        return obj.stock_quantity

    def get_reserved_quantity(self, obj):

        return obj.reserved_quantity

    def get_available_quantity(self, obj):

        return obj.available_quantity


class RawMaterialDeleteSerializer(serializers.Serializer):
    pass


class RawMaterialWarehouseStockSerializer(serializers.ModelSerializer):

    raw_material_name = serializers.CharField(
        source="raw_material.name",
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

    available_quantity = serializers.IntegerField(
        read_only=True,
    )

    class Meta:

        model = RawMaterialWarehouseStock

        fields = (
            "id",
            "raw_material",
            "raw_material_name",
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
        )

        read_only_fields = (
            "id",
            "available_quantity",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):

        raw_material = attrs.get(
            "raw_material",
            getattr(
                self.instance,
                "raw_material",
                None,
            ),
        )

        warehouse = attrs.get(
            "warehouse",
            getattr(
                self.instance,
                "warehouse",
                None,
            ),
        )

        department = attrs.get(
            "department",
            getattr(
                self.instance,
                "department",
                None,
            ),
        )

        rack = attrs.get(
            "rack",
            getattr(
                self.instance,
                "rack",
                None,
            ),
        )

        shelf = attrs.get(
            "shelf",
            getattr(
                self.instance,
                "shelf",
                None,
            ),
        )

        quantity = attrs.get(
            "quantity",
            getattr(
                self.instance,
                "quantity",
                0,
            ),
        )

        reserved_quantity = attrs.get(
            "reserved_quantity",
            getattr(
                self.instance,
                "reserved_quantity",
                0,
            ),
        )

        # =====================================================
        # Raw Material / Warehouse Company Validation
        # =====================================================

        if raw_material and warehouse:

            if raw_material.company_id != warehouse.company_id:

                raise serializers.ValidationError(
                    {
                        "warehouse": (
                            "Warehouse must belong to the "
                            "same company as the raw material."
                        )
                    }
                )

        # =====================================================
        # Department Validation
        # =====================================================

        if department:

            if not warehouse:

                raise serializers.ValidationError(
                    {
                        "warehouse": (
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

        # =====================================================
        # Rack Validation
        # =====================================================

        if rack:

            if not warehouse:

                raise serializers.ValidationError(
                    {"warehouse": ("Warehouse is required when " "rack is selected.")}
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

        # =====================================================
        # Shelf Validation
        # =====================================================

        if shelf:

            if not rack:

                raise serializers.ValidationError(
                    {"rack": ("Rack is required when " "shelf is selected.")}
                )

            if shelf.rack_id != rack.id:

                raise serializers.ValidationError(
                    {"shelf": ("Shelf must belong to " "the selected rack.")}
                )

        # =====================================================
        # Quantity Validation
        # =====================================================

        if reserved_quantity > quantity:

            raise serializers.ValidationError(
                {
                    "reserved_quantity": (
                        "Reserved quantity cannot be " "greater than quantity."
                    )
                }
            )

        return attrs


class RawMaterialStockMovementSerializer(serializers.ModelSerializer):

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

    class Meta:

        model = RawMaterialStockMovement

        fields = (
            "id",
            "company",
            "raw_material",
            "raw_material_name",
            "movement_type",
            "from_warehouse",
            "from_warehouse_name",
            "to_warehouse",
            "to_warehouse_name",
            "quantity",
            "remarks",
            "created_at",
        )

        read_only_fields = (
            "id",
            "company",
            "created_at",
        )


class RawMaterialStockTransferSerializer(serializers.Serializer):

    raw_material = serializers.PrimaryKeyRelatedField(
        queryset=RawMaterial.objects.all()
    )

    from_warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all()
    )

    to_warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())

    quantity = serializers.IntegerField(min_value=1)

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    def validate(self, attrs):

        company = self.context["request"].user

        raw_material = attrs["raw_material"]

        from_warehouse = attrs["from_warehouse"]

        to_warehouse = attrs["to_warehouse"]

        # =====================================================
        # Raw Material Company Validation
        # =====================================================

        if raw_material.company_id != company.id:

            raise serializers.ValidationError(
                {"raw_material": ("Raw material does not belong " "to your company.")}
            )

        # =====================================================
        # Source Warehouse Validation
        # =====================================================

        if from_warehouse.company_id != company.id:

            raise serializers.ValidationError(
                {
                    "from_warehouse": (
                        "Source warehouse does not belong " "to your company."
                    )
                }
            )

        # =====================================================
        # Destination Warehouse Validation
        # =====================================================

        if to_warehouse.company_id != company.id:

            raise serializers.ValidationError(
                {
                    "to_warehouse": (
                        "Destination warehouse does not belong " "to your company."
                    )
                }
            )

        # =====================================================
        # Same Warehouse Validation
        # =====================================================

        if from_warehouse.id == to_warehouse.id:

            raise serializers.ValidationError(
                {
                    "to_warehouse": (
                        "Source and destination warehouses " "must be different."
                    )
                }
            )

        # =====================================================
        # Source Stock Validation
        # =====================================================

        source_stock = RawMaterialWarehouseStock.objects.filter(
            raw_material=raw_material,
            warehouse=from_warehouse,
        ).first()

        if not source_stock:

            raise serializers.ValidationError(
                {
                    "from_warehouse": (
                        "No stock exists for this raw material "
                        "in the source warehouse."
                    )
                }
            )

        quantity = attrs["quantity"]

        if source_stock.available_quantity < quantity:

            raise serializers.ValidationError(
                {
                    "quantity": (
                        f"Insufficient available stock. "
                        f"Available quantity is "
                        f"{source_stock.available_quantity}."
                    )
                }
            )

        return attrs
