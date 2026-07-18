from django.contrib import admin
from .models import ComponentCategory, Component, ComponentDocument


@admin.register(ComponentCategory)
class ComponentCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "name",
        "code",
        "is_active",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
    )
    list_filter = (
        "company",
        "is_active",
    )
    ordering = ("name",)
    readonly_fields = (
        "created_at",
        "updated_at",
    )

# =====================================================
#                   COMPONENTS ADMIN
# =====================================================
@admin.register(Component)
class ComponentAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "component_code",
        "component_name",
        "product",
        "category",
        "component_type",
        "responsible_engineer",
        "target_completion",
        "priority",
        "status",
        "is_active",
        "created_at",
    )

    search_fields = (
        "component_name",
        "component_code",
        "responsible_engineer",
        "description",
        "remarks",
    )

    list_filter = (
        "company",
        "product",
        "category",
        "component_type",
        "priority",
        "status",
        "is_active",
        "created_at",
    )

    autocomplete_fields = (
        "company",
        "product",
        "category",
    )

    ordering = (
        "component_name",
    )

    readonly_fields = (
        "component_code",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "company",
                    "product",
                    "category",
                    "component_name",
                    "component_code",
                    "component_type",
                    "description",
                )
            },
        ),
        (
            "Technical Details",
            {
                "fields": (
                    "target_spec_rating",
                )
            },
        ),
        (
            "Project Information",
            {
                "fields": (
                    "responsible_engineer",
                    "target_completion",
                    "priority",
                    "status",
                )
            },
        ),
        (
            "Additional Information",
            {
                "fields": (
                    "remarks",
                    "is_active",
                )
            },
        ),
        (
            "Audit Information",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

# ==========================================================
# Component Document Admin
# ==========================================================
@admin.register(ComponentDocument)
class ComponentDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "document_name",
        "component",
        "document_type",
        "version",
        "is_active",
        "uploaded_at",
    )

    list_filter = (
        "document_type",
        "company",
        "is_active",
    )

    search_fields = (
        "document_name",
        "component__component_name",
        "component__component_code",
    )

    ordering = (
        "-uploaded_at",
    )

    readonly_fields = (
        "uploaded_at",
        "updated_at",
    )

    fieldsets = (
        ("Document Information", {
            "fields": (
                "company",
                "component",
                "document_name",
                "document_type",
                "file",
                "version",
                "description",
            )
        }),

        ("Status", {
            "fields": (
                "is_active",
            )
        }),

        ("Audit Information", {
            "fields": (
                "uploaded_at",
                "updated_at",
            )
        }),
    )