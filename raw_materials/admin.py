from django.contrib import admin

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
)


@admin.register(RawMaterial)
class RawMaterialAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "name",
        "code",
        "warehouse",
        "department",
        "rack",
        "shelf",
        "unit",
        "minimum_stock",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "description",
        "company__company_name",
        "warehouse__name",
        "department__name",
        "rack__name",
        "shelf__name",
    )

    list_filter = (
        "company",
        "warehouse",
        "department",
        "rack",
        "shelf",
        "unit",
        "is_active",
        "created_at",
    )

    autocomplete_fields = (
        "company",
        "warehouse",
        "department",
        "rack",
        "shelf",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "stock_quantity",
        "reserved_quantity",
        "available_quantity",
    )

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "company",
                    "name",
                    "code",
                    "description",
                    "unit",
                    "minimum_stock",
                    "is_active",
                )
            },
        ),
        (
            "Storage Location",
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
            "Inventory",
            {
                "fields": (
                    "stock_quantity",
                    "reserved_quantity",
                    "available_quantity",
                )
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    ordering = ("name",)


@admin.register(RawMaterialWarehouseStock)
class RawMaterialWarehouseStockAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "raw_material",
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
        "raw_material__name",
        "raw_material__code",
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
        "raw_material",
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


@admin.register(RawMaterialStockMovement)
class RawMaterialStockMovementAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "raw_material",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "quantity",
        "remarks",
        "created_at",
    )

    search_fields = (
        "raw_material__name",
        "raw_material__code",
        "company__company_name",
        "from_warehouse__name",
        "to_warehouse__name",
        "remarks",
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
        "raw_material",
        "from_warehouse",
        "to_warehouse",
    )

    readonly_fields = (
        "created_at",
    )

    ordering = ("-created_at",)

    fieldsets = (
        (
            "Movement Information",
            {
                "fields": (
                    "company",
                    "raw_material",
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