from rest_framework import serializers
from .models import ComponentCategory, Component, ComponentDocument

# ==============================================================
#                   COMPONENT CATEGORY sERIALIZER
# ==============================================================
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

# ======================================================
#           COMPONENT SERIALIZER
# ======================================================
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
    
# =============================================================
#           COMPONENT DOCUMENT SERIALIZER
# =============================================================
class ComponentDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComponentDocument
        fields = "__all__"
    
    def validate(self, attrs):
        component = attrs.get("component")
        document_type = attrs.get("document_type")

        queryset = ComponentDocument.objects.filter(
            component=component,
            document_type=document_type
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "document_type": "A document of this type already exists for the selected component."
            })

        return attrs