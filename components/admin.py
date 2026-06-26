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


@admin.register(Component)
class ComponentAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "component_code",
        "component_name",
        "product",
        "category",
        "component_type",
        "status",
        "priority",
        "is_active",
        "created_at",
    )

    search_fields = (
        "component_name",
        "component_code",
        "manufacturer",
        "part_number",
    )

    list_filter = (
        "company",
        "component_type",
        "status",
        "priority",
        "category",
        "product",
        "is_active",
    )

    autocomplete_fields = (
        "product",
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
                    "manufacturer",
                    "part_number",
                    "quantity",
                )
            },
        ),
        (
            "Status",
            {
                "fields": (
                    "priority",
                    "status",
                    "remarks",
                    "is_active",
                )
            },
        ),
        (
            "Audit",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )