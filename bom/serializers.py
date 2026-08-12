from rest_framework import serializers
from .models import BOM


class BOMSerializer(serializers.ModelSerializer):
    total_cost = serializers.ReadOnlyField()

    component_name = serializers.CharField(source="component.component_name", read_only=True)
    product_name = serializers.CharField(source="component.product.name", read_only=True)
    category_name = serializers.CharField(source="component.category.name", read_only=True)

    class Meta:
        model = BOM
        fields = [
            "id",
            "company",
            "component",
            "component_name",
            "product_name",
            "category_name",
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
            "component_name",
            "product_name",
            "category_name",
            "total_cost",
            "created_at",
            "updated_at",
        ]