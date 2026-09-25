from rest_framework import serializers
from .models import Warehouse, WarehouseDepartment, Rack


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

        if warehouse:

            if warehouse.company_id != company.id:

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

            # Exclude current object during UPDATE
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

        if warehouse:

            if warehouse.company_id != company.id:

                raise serializers.ValidationError({"warehouse": "Invalid warehouse."})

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
