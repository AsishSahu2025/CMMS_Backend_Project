from rest_framework import serializers
from .models import ComponentCategory, Component, ComponentDocument


# ==============================================================
#               COMPONENT CATEGORY SERIALIZER
# ==============================================================
class ComponentCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = ComponentCategory
        fields = "__all__"
        read_only_fields = ["company", "code"]

    def validate(self, attrs):
        company = self.instance.company if self.instance else self.context["request"].user

        name = attrs.get(
            "name",
            self.instance.name if self.instance else None
        )

        queryset = ComponentCategory.objects.filter(
            company=company,
            name__iexact=name,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "name": "A component category with this name already exists."
            })

        return attrs


# ==============================================================
#                   COMPONENT SERIALIZER
# ==============================================================
class ComponentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Component
        fields = "__all__"
        read_only_fields = ["company", "component_code"]

    def validate(self, attrs):
        company = self.instance.company if self.instance else self.context["request"].user

        component_name = attrs.get(
            "component_name",
            self.instance.component_name if self.instance else None,
        )

        product = attrs.get(
            "product",
            self.instance.product if self.instance else None,
        )

        category = attrs.get(
            "category",
            self.instance.category if self.instance else None,
        )

        if product and product.company != company:
            raise serializers.ValidationError({
                "product": "Invalid product."
            })

        if category and category.company != company:
            raise serializers.ValidationError({
                "category": "Invalid component category."
            })

        queryset = Component.objects.filter(
            company=company,
            product=product,
            category=category,
            component_name__iexact=component_name,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "component_name": "A component with this name already exists for this product and category."
            })

        return attrs


# ==============================================================
#             COMPONENT DOCUMENT SERIALIZER
# ==============================================================
class ComponentDocumentSerializer(serializers.ModelSerializer):

    class Meta:
        model = ComponentDocument
        fields = "__all__"
        read_only_fields = ["company"]

    def validate(self, attrs):
        company = self.instance.company if self.instance else self.context["request"].user

        component = attrs.get(
            "component",
            self.instance.component if self.instance else None,
        )

        document_type = attrs.get(
            "document_type",
            self.instance.document_type if self.instance else None,
        )

        if component and component.company != company:
            raise serializers.ValidationError({
                "component": "Invalid component."
            })

        queryset = ComponentDocument.objects.filter(
            company=company,
            component=component,
            document_type=document_type,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "document_type": "A document of this type already exists for the selected component."
            })

        return attrs

    # ==========================================================
    #               FILE SIZE VALIDATION
    # ==========================================================
    def validate_file(self, value):
        max_size = 10 * 1024 * 1024 # (10MB)

        if value.size > max_size:
            raise serializers.ValidationError(
                "File size cannot exceed 10 MB."
            )

        return value