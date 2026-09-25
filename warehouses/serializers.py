from rest_framework import serializers

from .models import Warehouse, Rack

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
                {"warehouse_type": ("Invalid warehouse type.")}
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

        if warehouse and warehouse.company_id != company.id:
            raise serializers.ValidationError({"warehouse": ("Invalid warehouse.")})

        code = attrs.get(
            "code",
            self.instance.code if self.instance else None,
        )

        queryset = Rack.objects.filter(
            warehouse=warehouse,
            code__iexact=code,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                {
                    "code": (
                        "A rack with this code already exists "
                        "in the selected warehouse."
                    )
                }
            )

        return attrs
