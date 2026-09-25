from rest_framework import serializers
from .models import ComponentCategory, Component
from warehouses.models import Warehouse

# ==============================================================
#               COMPONENT CATEGORY SERIALIZER
# ==============================================================


class ComponentCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = ComponentCategory
        fields = "__all__"
        read_only_fields = [
            "company",
            "code",
        ]

    def validate(self, attrs):

        company = (
            self.instance.company if self.instance else self.context["request"].user
        )

        name = attrs.get(
            "name",
            self.instance.name if self.instance else None,
        )

        queryset = ComponentCategory.objects.filter(
            company=company,
            name__iexact=name,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():

            raise serializers.ValidationError(
                {"name": "A component category with this name already exists."}
            )

        return attrs


# ==============================================================
#                   COMPONENT SERIALIZER
# ==============================================================


class ComponentSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
    )

    product_name = serializers.CharField(
        source="product.name",
        read_only=True,
    )

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
        allow_null=True,
    )

    category = serializers.PrimaryKeyRelatedField(
        queryset=ComponentCategory.objects.all(),
        write_only=True,
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Component
        fields = "__all__"
        read_only_fields = [
            "company",
        ]

    def to_representation(self, instance):

        data = super().to_representation(instance)

        data["priority"] = instance.get_priority_display()

        data["status"] = instance.get_status_display()

        return data

    def validate(self, attrs):

        company = (
            self.instance.company if self.instance else self.context["request"].user
        )

        product = attrs.get(
            "product",
            self.instance.product if self.instance else None,
        )

        category = attrs.get(
            "category",
            self.instance.category if self.instance else None,
        )

        warehouse = attrs.get(
            "warehouse",
            self.instance.warehouse if self.instance else None,
        )

        component_name = attrs.get(
            "component_name",
            self.instance.component_name if self.instance else None,
        )

        if product and product.company != company:

            raise serializers.ValidationError({"product": "Invalid product."})

        if category and category.company != company:

            raise serializers.ValidationError(
                {"category": "Invalid component category."}
            )

        if warehouse and warehouse.company != company:

            raise serializers.ValidationError({"warehouse": "Invalid warehouse."})

        if (
            Component.objects.filter(
                company=company,
                product=product,
                category=category,
                component_name__iexact=component_name,
            )
            .exclude(
                pk=self.instance.pk if self.instance else None,
            )
            .exists()
        ):

            raise serializers.ValidationError(
                {
                    "component_name": (
                        "A component with this name already exists "
                        "for this product and category."
                    )
                }
            )

        return attrs
