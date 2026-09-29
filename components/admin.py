from django.contrib import admin

from .models import (
    ComponentCategory,
    Component,
    ComponentWarehouseStock,
)

# =====================================================
#                 COMPONENT CATEGORY ADMIN
# =====================================================


@admin.register(ComponentCategory)
class ComponentCategoryAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "name",
        "code",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "description",
        "company__company_name",
    )

    list_filter = (
        "company",
        "is_active",
        "created_at",
    )

    autocomplete_fields = ("company",)

    readonly_fields = (
        "code",
        "created_at",
        "updated_at",
    )

    ordering = ("name",)

    fieldsets = (
        (
            "Category Information",
            {
                "fields": (
                    "company",
                    "name",
                    "code",
                    "description",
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


# =====================================================
#                     COMPONENT ADMIN
# =====================================================


@admin.register(Component)
class ComponentAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "component_name",
        "product",
        "category",
        "warehouse",
        "department",
        "rack",
        "shelf",
        "responsible_engineer",
        "target_completion",
        "priority",
        "status",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "component_name",
        "description",
        "responsible_engineer",
        "target_spec_rating",
        "product__name",
        "product__product_uid",
        "product__sku",
        "category__name",
        "category__code",
        "warehouse__name",
        "department__name",
        "rack__name",
        "shelf__name",
    )

    list_filter = (
        "company",
        "product",
        "category",
        "warehouse",
        "department",
        "rack",
        "shelf",
        "priority",
        "status",
        "is_active",
        "created_at",
    )

    autocomplete_fields = (
        "company",
        "product",
        "category",
        "warehouse",
        "department",
        "rack",
        "shelf",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("component_name",)

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "company",
                    "product",
                    "category",
                    "component_name",
                    "description",
                )
            },
        ),
        (
            "Location",
            {
                "fields": (
                    "warehouse",
                    "department",
                    "rack",
                    "shelf",
                )
            },
        ),
        (
            "Technical Details",
            {"fields": ("target_spec_rating",)},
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
            {"fields": ("is_active",)},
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


# =====================================================
#             COMPONENT WAREHOUSE STOCK ADMIN
# =====================================================


@admin.register(ComponentWarehouseStock)
class ComponentWarehouseStockAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "component",
        "warehouse",
        "department",
        "rack",
        "shelf",
        "quantity",
        "reserved_quantity",
        "available_quantity",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "component__component_name",
        "component__product__name",
        "component__product__product_uid",
        "component__product__sku",
        "component__category__name",
        "warehouse__name",
        "department__name",
        "rack__name",
        "shelf__name",
    )

    list_filter = (
        "warehouse",
        "department",
        "rack",
        "shelf",
        "created_at",
        "updated_at",
    )

    autocomplete_fields = (
        "component",
        "warehouse",
        "department",
        "rack",
        "shelf",
    )

    readonly_fields = (
        "available_quantity",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    fieldsets = (
        (
            "Component Stock",
            {
                "fields": (
                    "component",
                    "warehouse",
                    "department",
                    "rack",
                    "shelf",
                )
            },
        ),
        (
            "Quantity",
            {
                "fields": (
                    "quantity",
                    "reserved_quantity",
                    "available_quantity",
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
