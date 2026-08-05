from rest_framework import serializers
from .models import BOM, BOMItem


# ==============================================================
#                       BOM SERIALIZER
# ==============================================================
class BOMSerializer(serializers.ModelSerializer):
    total_amount = serializers.ReadOnlyField()

    class Meta:
        model = BOM
        fields = "__all__"
        read_only_fields = [
            "company",
            "total_amount",
        ]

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
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "version": "A BOM with this version already exists for the selected product."
            })

        return attrs

# ==============================================================
#                    BOM ITEM SERIALIZER
# ==============================================================
class BOMItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = BOMItem
        fields = "__all__"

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

        sequence = attrs.get(
            "sequence",
            self.instance.sequence if self.instance else None
        )

        queryset = BOMItem.objects.filter(
            bom=bom,
            component=component,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "component": "This component already exists in the selected BOM."
            })

        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

        if sequence is not None and sequence <= 0:
            raise serializers.ValidationError({
                "sequence": "Sequence must be greater than zero."
            })

        return attrs