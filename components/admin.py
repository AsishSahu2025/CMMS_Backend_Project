from django.contrib import admin
from .models import ComponentCategory, Component


@admin.register(ComponentCategory)
class ComponentCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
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
        "component_name",
        "category",
        "product",
        "warehouse",
        "responsible_engineer",
        "target_completion",
        "priority",
        "status",
        "is_active",
        "created_at",
    )

    search_fields = (
        "component_name",
        "responsible_engineer",
        "description",
        "warehouse__name",
    )

    list_filter = (
        "company",
        "product",
        "warehouse",
        "category",
        "priority",
        "status",
        "is_active",
        "created_at",
    )

    autocomplete_fields = (
        "company",
        "product",
        "warehouse",
        "category",
    )

    ordering = (
        "component_name",
    )

    readonly_fields = (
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
                    "warehouse",
                    "category",
                    "component_name",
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
