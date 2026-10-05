from rest_framework import serializers

from products.models import ProductRawMaterial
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

    raw_material_quantity = serializers.SerializerMethodField()

    raw_material_unit = serializers.SerializerMethodField()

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
            "raw_material_quantity",
            "raw_material_unit",
            "bom_name",
            "part_number",
            "manufacturer",
            "unit_cost",
            "total_price",
            "supplier",
            "lead_time",
            "remarks",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "raw_material_quantity",
            "raw_material_unit",
            "unit_cost",
            "total_price",
            "created_at",
            "updated_at",
        ]

    def get_raw_material_quantity(self, obj):

        product_raw_material = ProductRawMaterial.objects.filter(
            product=obj.product,
            raw_material=obj.raw_material,
        ).first()

        if not product_raw_material:
            return None

        return product_raw_material.quantity

    def get_raw_material_unit(self, obj):

        product_raw_material = ProductRawMaterial.objects.filter(
            product=obj.product,
            raw_material=obj.raw_material,
        ).first()

        if not product_raw_material:
            return None

        return product_raw_material.unit
