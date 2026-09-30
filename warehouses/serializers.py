from rest_framework import serializers
from .models import Warehouse, WarehouseDepartment, Rack, Shelf


from rest_framework import serializers

from .models import WarehouseType

# =============================================================
#                    WAREHOUSE TYPE SERIALIZER
# =============================================================
class WarehouseTypeCreateSerializer(serializers.ModelSerializer):

    company = serializers.PrimaryKeyRelatedField(
        read_only=True
    )

    class Meta:
        model = WarehouseType
        fields = (
            "id",
            "company",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "company",
            "created_at",
            "updated_at",
        )

    def validate_name(self, value):
        company = self.context["request"].user

        if WarehouseType.objects.filter(
            company=company,
            name__iexact=value
        ).exists():
            raise serializers.ValidationError(
                "Warehouse type with this name already exists."
            )

        return value

    def create(self, validated_data):
        company = self.context["request"].user

        return WarehouseType.objects.create(
            company=company,
            **validated_data
        )


class WarehouseTypeUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = WarehouseType
        fields = (
            "name",
            "description",
            "is_active",
        )

    def validate_name(self, value):
        company = self.instance.company

        if WarehouseType.objects.filter(
            company=company,
            name__iexact=value
        ).exclude(
            id=self.instance.id
        ).exists():
            raise serializers.ValidationError(
                "Warehouse type with this name already exists."
            )

        return value


class WarehouseTypeListSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True
    )

    class Meta:
        model = WarehouseType
        fields = (
            "id",
            "company_name",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        )


class WarehouseTypeDetailSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True
    )

    class Meta:
        model = WarehouseType
        fields = (
            "id",
            "company_name",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        )


class WarehouseTypeDeleteSerializer(serializers.Serializer):
    pass

# =============================================================
#                    WAREHOUSE SERIALIZER
# =============================================================
class WarehouseSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
    )

    warehouse_type_name = serializers.CharField(
        source="warehouse_type.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Warehouse
        fields = "__all__"

        read_only_fields = [
            "company",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        company = self.context["request"].user

        warehouse_type = attrs.get(
            "warehouse_type",
            self.instance.warehouse_type if self.instance else None,
        )

        if warehouse_type and warehouse_type.company_id != company.id:
            raise serializers.ValidationError(
                {"warehouse_type": "Invalid warehouse type."}
            )

        return attrs


# =============================================================
#              WAREHOUSE DEPARTMENT SERIALIZER
# =============================================================
class WarehouseDepartmentSerializer(serializers.ModelSerializer):

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
    )

    company_name = serializers.CharField(
        source="warehouse.company.company_name",
        read_only=True,
    )

    class Meta:
        model = WarehouseDepartment
        fields = "__all__"

        read_only_fields = [
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        request = self.context["request"]
        company = request.user

        warehouse = attrs.get(
            "warehouse",
            self.instance.warehouse if self.instance else None,
        )

        if warehouse and warehouse.company_id != company.id:
            raise serializers.ValidationError(
                {
                    "warehouse": "Invalid warehouse. "
                    "The selected warehouse does not "
                    "belong to your company."
                }
            )

        name = attrs.get(
            "name",
            self.instance.name if self.instance else None,
        )

        if warehouse and name:
            queryset = WarehouseDepartment.objects.filter(
                warehouse=warehouse,
                name__iexact=name,
            )

            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError(
                    {
                        "name": "This department already exists "
                        "in the selected warehouse."
                    }
                )

        return attrs


# =============================================================
#                       RACK SERIALIZER
# =============================================================
class RackSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
    )

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Rack
        fields = "__all__"

        read_only_fields = [
            "company",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        company = self.context["request"].user

        warehouse = attrs.get(
            "warehouse",
            self.instance.warehouse if self.instance else None,
        )

        department = attrs.get(
            "department",
            self.instance.department if self.instance else None,
        )

        if warehouse and warehouse.company_id != company.id:
            raise serializers.ValidationError({"warehouse": "Invalid warehouse."})

        if department and warehouse:
            if department.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {"department": "Department must belong to the selected warehouse."}
                )

        code = attrs.get(
            "code",
            self.instance.code if self.instance else None,
        )

        if warehouse and code:
            queryset = Rack.objects.filter(
                warehouse=warehouse,
                code__iexact=code,
            )

            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError(
                    {
                        "code": "A rack with this code already "
                        "exists in the selected warehouse."
                    }
                )

        return attrs


# =============================================================
#                       SHELF SERIALIZER
# =============================================================
class ShelfSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
    )

    rack_name = serializers.CharField(
        source="rack.name",
        read_only=True,
    )

    rack_code = serializers.CharField(
        source="rack.code",
        read_only=True,
    )

    class Meta:
        model = Shelf
        fields = "__all__"

        read_only_fields = [
            "company",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        company = self.context["request"].user

        rack = attrs.get(
            "rack",
            self.instance.rack if self.instance else None,
        )

        if rack and rack.company_id != company.id:
            raise serializers.ValidationError({"rack": "Invalid rack."})

        code = attrs.get(
            "code",
            self.instance.code if self.instance else None,
        )

        if rack and code:
            queryset = Shelf.objects.filter(
                rack=rack,
                code__iexact=code,
            )

            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError(
                    {
                        "code": "A shelf with this code already "
                        "exists in the selected rack."
                    }
                )

        return attrs
