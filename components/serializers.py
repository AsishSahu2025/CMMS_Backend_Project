from rest_framework import serializers
from .models import ComponentCategory, Component

class ComponentCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ComponentCategory
        fields = "__all__"
        read_only_fields = ["code"]

    def validate(self, attrs):
        company = attrs.get("company")
        name = attrs.get("name")

        queryset = ComponentCategory.objects.filter(
            company=company,
            name__iexact=name
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "name": "A component category with this name already exists for this company."
            })

        return attrs


class ComponentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Component
        fields = "__all__"
        read_only_fields = ["component_code"]

    def validate(self, attrs):
        component_name = attrs.get("component_name")
        product = attrs.get("product")
        category = attrs.get("category")

        queryset = Component.objects.filter(
            component_name__iexact=component_name,
            product=product,
            category=category,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "component_name": "A component with this name already exists for the selected product and category."
            })

        return attrs