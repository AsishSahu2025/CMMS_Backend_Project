from django.contrib import admin

from .models import (
    ComponentCategory,
    Component,
    ComponentWarehouseStock,
    ComponentStockMovement,
)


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


@admin.register(ComponentStockMovement)
class ComponentStockMovementAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "component",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "quantity",
        "remarks",
        "created_at",
    )

    search_fields = (
        "component__component_name",
        "component__product__name",
        "component__product__product_uid",
        "component__product__sku",
        "from_warehouse__name",
        "to_warehouse__name",
        "remarks",
        "company__company_name",
    )

    list_filter = (
        "company",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "created_at",
    )

    autocomplete_fields = (
        "company",
        "component",
        "from_warehouse",
        "to_warehouse",
    )

    readonly_fields = ("created_at",)

    ordering = ("-created_at",)

    fieldsets = (
        (
            "Movement Information",
            {
                "fields": (
                    "company",
                    "component",
                    "movement_type",
                    "quantity",
                )
            },
        ),
        (
            "Warehouse Transfer",
            {
                "fields": (
                    "from_warehouse",
                    "to_warehouse",
                )
            },
        ),
        (
            "Additional Information",
            {
                "fields": (
                    "remarks",
                    "created_at",
                )
            },
        ),
    )
