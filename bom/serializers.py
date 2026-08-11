from rest_framework import serializers
from .models import BOM


class BOMSerializer(serializers.ModelSerializer):
    total_cost = serializers.ReadOnlyField()

    class Meta:
        model = BOM
        fields = [
            "id",
            "company",
            "component",
            "bom_name",
            "part_number",
            "manufacturer",
            "quantity",
            "unit",
            "unit_cost",
            "supplier",
            "lead_time",
            "remarks",
            "is_active",
            "total_cost",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "total_cost",
            "created_at",
            "updated_at",
        ]