from django.contrib import admin
from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "company",
        "document_name",
        "content_type",
        "object_id",
        "uploaded_at",
    )

    search_fields = (
        "document_name",
        "company__company_name",
    )

    list_filter = (
        "company",
        "content_type",
        "uploaded_at",
    )

    autocomplete_fields = (
        "company",
    )

    readonly_fields = (
        "uploaded_at",
        "updated_at",
    )

    ordering = (
        "-uploaded_at",
    )

    fieldsets = (
        (
            "Document Information",
            {
                "fields": (
                    "company",
                    "content_type",
                    "object_id",
                    "document_name",
                    "file",
                )
            },
        ),
        (
            "Audit Information",
            {
                "fields": (
                    "uploaded_at",
                    "updated_at",
                )
            },
        ),
    )