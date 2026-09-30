from django.contrib import admin
from .models import (
    ProductCategory,
    Product,
    ProductStockMovement,
    SequenceGenerator,
    ProductWarehouseStock,
)


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "category_name",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "category_name",
        "description",
    )

    list_filter = (
        "company",
        "is_active",
        "created_at",
    )

    autocomplete_fields = ("company",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "product_uid",
        "name",
        "product_category",
        "warehouse",
        "department",
        "rack",
        "shelf",
        "sku",
        "price",
        "cost_price",
        "stock_quantity",
        "reserved_quantity",
        "available_quantity",
        "product_status",
        "status",
        "is_active",
        "created_at",
    )

    search_fields = (
        "product_uid",
        "name",
        "sku",
        "product_serial_num",
        "model_number",
        "part_number",
        "project_name",
        "lead_engineer",
        "design_owner",
    )

    list_filter = (
        "company",
        "product_category",
        "warehouse",
        "department",
        "rack",
        "shelf",
        "lifecycle_stage",
        "status",
        "product_status",
        "is_active",
        "created_at",
    )

    autocomplete_fields = (
        "company",
        "product_category",
        "warehouse",
        "department",
        "rack",
        "shelf",
    )

    readonly_fields = (
        "stock_quantity",
        "reserved_quantity",
        "available_quantity",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "company",
                    "product_category",
                    "product_uid",
                    "name",
                    "description",
                    "product_serial_num",
                    "product_version",
                    "bom_version",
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
            "Product Lifecycle",
            {
                "fields": (
                    "lifecycle_stage",
                    "current_trl",
                    "target_trl",
                    "project_name",
                    "lead_engineer",
                    "design_owner",
                    "start_date",
                    "target_date",
                    "status",
                    "product_status",
                )
            },
        ),
        (
            "Technical Details",
            {
                "fields": (
                    "model_number",
                    "part_number",
                    "firmware_version",
                    "hardware_version",
                    "processor",
                    "memory",
                    "storage",
                    "power_supply",
                    "connectivity",
                    "interfaces",
                    "enclosure_type",
                    "dimensions",
                )
            },
        ),
        (
            "Inventory",
            {
                "fields": (
                    "sku",
                    "price",
                    "cost_price",
                    "stock_quantity",
                    "reserved_quantity",
                    "available_quantity",
                    "image",
                    "qr_code",
                    "expire_date",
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

@admin.register(SequenceGenerator)
class SequenceGeneratorAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "entity_name",
        "next_sequence",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "company__company_name",
        "entity_name",
    )

    list_filter = (
        "company",
        "entity_name",
        "created_at",
    )

    autocomplete_fields = ("company",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)


@admin.register(ProductWarehouseStock)
class ProductWarehouseStockAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "product",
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
        "product__name",
        "product__product_uid",
        "product__sku",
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
    )

    autocomplete_fields = (
        "product",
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
            "Product Stock",
            {
                "fields": (
                    "product",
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

@admin.register(ProductStockMovement)
class ProductStockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "quantity",
        "company",
        "created_at",
    )
    list_filter = (
        "movement_type",
        "company",
        "from_warehouse",
        "to_warehouse",
        "created_at",
    )
    search_fields = (
        "product__name",
        "product__product_uid",
        "remarks",
        "from_warehouse__name",
        "to_warehouse__name",
    )
    readonly_fields = ("created_at",)
    autocomplete_fields = (
        "company",
        "product",
        "from_warehouse",
        "to_warehouse",
    )
    ordering = ("-created_at",)
    list_per_page = 25

    fieldsets = (
        (
            "Movement Info",
            {
                "fields": (
                    "company",
                    "product",
                    "movement_type",
                    "quantity",
                    "remarks",
                )
            },
        ),
        (
            "Warehouses",
            {
                "fields": (
                    "from_warehouse",
                    "to_warehouse",
                )
            },
        ),
        (
            "Timestamps",
            {
                "fields": ("created_at",),
            },
        ),
    )