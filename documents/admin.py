from django.contrib import admin
from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):

    list_display = (
        "document_name",
        "company",
        "document_type",
        "content_type",
        "object_id",
        "version",
        "is_active",
        "uploaded_at",
    )

    search_fields = (
        "document_name",
        "description",
        "version",
    )

    list_filter = (
        "company",
        "document_type",
        "content_type",
        "is_active",
    )

    raw_id_fields = (
        "company",
        "content_type",
    )

    ordering = (
        "-uploaded_at",
    )

    readonly_fields = (
        "uploaded_at",
        "updated_at",
    )