from rest_framework import serializers

from .models import ProductRawMaterialBOM


class ProductRawMaterialBOMSerializer(serializers.ModelSerializer):

    product_name = serializers.CharField(
        source="product.name",
        read_only=True,
    )

    component_name = serializers.CharField(
        source="component.component_name",
        read_only=True,
    )

    raw_material_name = serializers.CharField(
        source="raw_material.name",
        read_only=True,
    )

    class Meta:
        model = ProductRawMaterialBOM

        fields = [
            "id",
            "product",
            "product_name",
            "component",
            "component_name",
            "raw_material",
            "raw_material_name",
            "bom_name",
            "part_number",
            "manufacturer",
            "unit_cost",
            "supplier",
            "lead_time",
            "remarks",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "unit_cost",
            "created_at",
            "updated_at",
        ]
