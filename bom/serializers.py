from rest_framework import serializers
from components.serializers import ComponentSerializer
from .models import BOM, BOMItem


# ==============================================================
#                       BOM ITEM SERIALIZER
# ==============================================================

class BOMItemSerializer(serializers.ModelSerializer):

    component_details = ComponentSerializer(
        source="component",
        read_only=True
    )

    total_cost = serializers.ReadOnlyField()

    class Meta:
        model = BOMItem
        fields = [
            "id",
            "bom",
            "component",
            "component_details",
            "part_number",
            "manufacturer",
            "quantity",
            "unit",
            "unit_cost",
            "total_cost",
            "supplier",
            "lead_time",
            "remarks",
        ]

    def validate(self, attrs):

        bom = attrs.get(
            "bom", 
            self.instance.bom if self.instance else None
        )

        component = attrs.get(
            "component",
            self.instance.component if self.instance else None
        )

        quantity = attrs.get(
            "quantity",
            self.instance.quantity if self.instance else None
        )

        # ------------------------------------------------------
        # Duplicate component in same BOM
        # ------------------------------------------------------

        queryset = BOMItem.objects.filter(
            bom=bom,
            component=component,
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError({
                "component": (
                    "This component already exists "
                    "in the selected BOM."
                )
            })

        # ------------------------------------------------------
        # Quantity validation
        # ------------------------------------------------------

        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

        # ------------------------------------------------------
        # Component and BOM Product Validation
        # ------------------------------------------------------

        if bom and component:

            if bom.product_id != component.product_id:
                raise serializers.ValidationError({
                    "component": (
                        "The selected component does not belong "
                        "to the BOM product."
                    )
                })

            if bom.company_id != component.company_id:
                raise serializers.ValidationError({
                    "component": (
                        "The selected component does not belong "
                        "to the BOM company."
                    )
                })

        return attrs


# ==============================================================
#                         BOM SERIALIZER
# ==============================================================

class BOMSerializer(serializers.ModelSerializer):

    total_amount = serializers.ReadOnlyField()

    # All BOM Items
    items = BOMItemSerializer(
        many=True,
        read_only=True
    )

    # Number of components/items
    component_count = serializers.SerializerMethodField()

    class Meta:
        model = BOM

        fields = [
            "id",
            "company",
            "product",
            "bom_name",
            "version",
            "status",
            "is_active",
            "total_amount",
            "component_count",
            "items",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "company",
            "total_amount",
            "component_count",
            "items",
            "created_at",
            "updated_at",
        ]

    def get_component_count(self, obj):
        return obj.items.count()

    def validate(self, attrs):

        product = attrs.get(
            "product",
            self.instance.product if self.instance else None
        )

        version = attrs.get(
            "version",
            self.instance.version if self.instance else None
        )

        queryset = BOM.objects.filter(
            product=product,
            version=version,
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError({
                "version": (
                    "A BOM with this version already exists "
                    "for the selected product."
                )
            })

        return attrs