from rest_framework import serializers
from .models import (
    WarehouseType,
    Warehouse,
    WarehouseDocument,
    WarehouseDepartment,
    Rack,
    Shelf,
)


# ==========================================================
#                  WAREHOUSE TYPE SERIALIZER
# ==========================================================
class WarehouseTypeSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(source="company.company_name", read_only=True)

    class Meta:
        model = WarehouseType
        fields = [
            "id",
            "company",
            "company_name",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "company_name",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        company = attrs.get("company", getattr(self.instance, "company", None))
        name = attrs.get("name", getattr(self.instance, "name", None))

        if company and name:
            queryset = WarehouseType.objects.filter(
                company=company,
                name__iexact=name.strip(),
                is_active=True,
            )
            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError(
                    {"name": "This warehouse type already exists for this company."}
                )

        return attrs


# ==========================================================
#                    WAREHOUSE SERIALIZER
# ==========================================================
class WarehouseSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(source="company.company_name", read_only=True)
    warehouse_type_name = serializers.CharField(
        source="warehouse_type.name", read_only=True
    )

    class Meta:
        model = Warehouse
        fields = [
            "id",
            "company",
            "company_name",
            "warehouse_type",
            "warehouse_type_name",
            "name",
            "code",
            "status",
            "business_unit",
            "address",
            "city",
            "district",
            "state",
            "pin_code",
            "country",
            "latitude",
            "longitude",
            "geofence_radius",
            "manager_name",
            "manager_employee_id",
            "manager_mobile",
            "manager_email",
            "alternate_contact_name",
            "alternate_contact_mobile",
            "total_area",
            "storage_capacity",
            "current_utilization",
            "number_of_racks",
            "number_of_bins",
            "inventory_categories_allowed",
            "batch_tracking",
            "serial_tracking",
            "lot_tracking",
            "issue_method",
            "minimum_stock_control",
            "reorder_control",
            "negative_stock_allowed",
            "receiving_enabled",
            "dispatch_enabled",
            "warehouse_transfer_enabled",
            "customer_dispatch_enabled",
            "return_receiving_enabled",
            "manufacturing_issue_enabled",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "company_name",
            "warehouse_type_name",
            "code",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        company = attrs.get("company", getattr(self.instance, "company", None))
        warehouse_type = attrs.get(
            "warehouse_type", getattr(self.instance, "warehouse_type", None)
        )
        name = attrs.get("name", getattr(self.instance, "name", None))

        if warehouse_type:
            if not warehouse_type.is_active:
                raise serializers.ValidationError(
                    {"warehouse_type": "Cannot select an inactive warehouse type."}
                )
            if company and warehouse_type.company_id != company.id:
                raise serializers.ValidationError(
                    {"warehouse_type": "Warehouse type must belong to your company."}
                )

        if company and name:
            queryset = Warehouse.objects.filter(
                company=company,
                name__iexact=name.strip(),
                is_active=True,
            )
            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError(
                    {"name": "This warehouse already exists for this company."}
                )

        current_utilization = attrs.get(
            "current_utilization",
            getattr(self.instance, "current_utilization", 0),
        )
        if current_utilization is not None:
            if current_utilization < 0:
                raise serializers.ValidationError(
                    {"current_utilization": "Current utilization cannot be negative."}
                )
            if current_utilization > 100:
                raise serializers.ValidationError(
                    {
                        "current_utilization": "Current utilization cannot be greater than 100."
                    }
                )

        geofence_radius = attrs.get(
            "geofence_radius",
            getattr(self.instance, "geofence_radius", None),
        )
        if geofence_radius is not None and geofence_radius < 0:
            raise serializers.ValidationError(
                {"geofence_radius": "Geofence radius cannot be negative."}
            )

        return attrs


# ==========================================================
#                WAREHOUSE DOCUMENT SERIALIZER
# ==========================================================
class WarehouseDocumentSerializer(serializers.ModelSerializer):

    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    document_type_display = serializers.CharField(
        source="get_document_type_display", read_only=True
    )

    class Meta:
        model = WarehouseDocument
        fields = [
            "id",
            "warehouse",
            "warehouse_name",
            "document_type",
            "document_type_display",
            "document",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "warehouse_name",
            "document_type_display",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        warehouse = attrs.get(
            "warehouse",
            getattr(self.instance, "warehouse", None),
        )

        request = self.context.get("request")
        company = None
        if request and request.user and request.user.is_authenticated:
            company = getattr(request.user, "company", None)

        if warehouse:
            if not warehouse.is_active:
                raise serializers.ValidationError(
                    {"warehouse": "Cannot select an inactive warehouse."}
                )
            if company and warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {"warehouse": "Warehouse does not belong to your company."}
                )

        return attrs


# ==========================================================
#              WAREHOUSE DEPARTMENT SERIALIZER
# ==========================================================
class WarehouseDepartmentSerializer(serializers.ModelSerializer):

    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    class Meta:
        model = WarehouseDepartment
        fields = [
            "id",
            "warehouse",
            "warehouse_name",
            "name",
            "code",
            "description",
            "photo",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "warehouse_name",
            "code",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        warehouse = attrs.get(
            "warehouse",
            getattr(self.instance, "warehouse", None),
        )
        name = attrs.get("name", getattr(self.instance, "name", None))

        request = self.context.get("request")
        company = None
        if request and request.user and request.user.is_authenticated:
            company = getattr(request.user, "company", None)

        if warehouse:
            if not warehouse.is_active:
                raise serializers.ValidationError(
                    {"warehouse": "Cannot select an inactive warehouse."}
                )
            if company and warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {"warehouse": "Warehouse does not belong to your company."}
                )

        if warehouse and name:
            queryset = WarehouseDepartment.objects.filter(
                warehouse=warehouse,
                name__iexact=name.strip(),
                is_active=True,
            )
            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError(
                    {"name": "This department already exists in this warehouse."}
                )

        return attrs


# ==========================================================
#                     RACK SERIALIZER
# ==========================================================
class RackSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(source="company.company_name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Rack
        fields = [
            "id",
            "company",
            "company_name",
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "name",
            "code",
            "description",
            "photo",
            "capacity",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "company_name",
            "warehouse_name",
            "department_name",
            "code",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        company = attrs.get("company", getattr(self.instance, "company", None))
        warehouse = attrs.get("warehouse", getattr(self.instance, "warehouse", None))
        department = attrs.get("department", getattr(self.instance, "department", None))

        request = self.context.get("request")
        if request and request.user and request.user.is_authenticated:
            user_company = getattr(request.user, "company", None)
            if user_company:
                company = user_company

        if warehouse:
            if not warehouse.is_active:
                raise serializers.ValidationError(
                    {"warehouse": "Cannot select an inactive warehouse."}
                )
            if company and warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {"warehouse": "Warehouse must belong to your company."}
                )

        if department:
            if not department.is_active:
                raise serializers.ValidationError(
                    {"department": "Cannot select an inactive department."}
                )
            if warehouse and department.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {"department": "Department must belong to the selected warehouse."}
                )

        return attrs


# ==========================================================
#                     SHELF SERIALIZER
# ==========================================================
class ShelfSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(source="company.company_name", read_only=True)
    rack_name = serializers.CharField(source="rack.name", read_only=True)
    rack_code = serializers.CharField(source="rack.code", read_only=True)
    warehouse_name = serializers.CharField(source="rack.warehouse.name", read_only=True)

    class Meta:
        model = Shelf
        fields = [
            "id",
            "company",
            "company_name",
            "rack",
            "rack_name",
            "rack_code",
            "warehouse_name",
            "name",
            "code",
            "description",
            "photo",
            "capacity",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "company_name",
            "rack_name",
            "rack_code",
            "warehouse_name",
            "code",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        company = attrs.get("company", getattr(self.instance, "company", None))
        rack = attrs.get("rack", getattr(self.instance, "rack", None))

        request = self.context.get("request")
        if request and request.user and request.user.is_authenticated:
            user_company = getattr(request.user, "company", None)
            if user_company:
                company = user_company

        if rack:
            if not rack.is_active:
                raise serializers.ValidationError(
                    {"rack": "Cannot select an inactive rack."}
                )
            if not rack.warehouse.is_active:
                raise serializers.ValidationError(
                    {"rack": "Cannot select a rack in an inactive warehouse."}
                )
            if company and rack.company_id != company.id:
                raise serializers.ValidationError(
                    {"rack": "Rack must belong to your company."}
                )

        return attrs
