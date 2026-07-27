from django.contrib import admin
from .models import ComponentCategory, Component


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
        # "category",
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
        # "category",
        "component_type",
        "priority",
        "status",
        "is_active",
        "created_at",
    )

    autocomplete_fields = (
        "company",
        "product",
        # "category",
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
                    # "category",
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
