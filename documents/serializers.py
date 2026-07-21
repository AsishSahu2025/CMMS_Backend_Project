from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType

from .models import Document


class DocumentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Document
        fields = "__all__"
        read_only_fields = [
            "company",
        ]

    def validate(self, attrs):

        company = (
            self.instance.company
            if self.instance
            else self.context["request"].user
        )

        content_type = attrs.get(
            "content_type",
            self.instance.content_type if self.instance else None,
        )

        object_id = attrs.get(
            "object_id",
            self.instance.object_id if self.instance else None,
        )

        document_name = attrs.get(
            "document_name",
            self.instance.document_name if self.instance else None,
        )

        queryset = Document.objects.filter(
            company=company,
            content_type=content_type,
            object_id=object_id,
            document_name__iexact=document_name,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError({
                "document_name": "A document with this name already exists."
            })

        return attrs
    # ====================================
    #           FILEB SIZE VALIDATION
    # ====================================
    def validate_file(self, value):

        max_size = 10 * 1024 * 1024   

        if value.size > max_size:
            raise serializers.ValidationError(
                "File size cannot exceed 10 MB."
            )

        return value