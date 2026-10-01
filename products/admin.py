from django.contrib import admin

from .models import (
    Product,
    ProductCategory,
    ProductComponent,
    ProductRawMaterial,
    SequenceGenerator,
    ProductWarehouseStock,
    ProductStockMovement,
    ProductDocument,
)


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "company",
        "category_name",
        "description",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "category_name",
        "description",
        "company__company_name",
    )
    list_filter = (
        "is_active",
        "created_at",
        "updated_at",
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
        "product_code",
        "name",
        "company",
        "product_category",
        "project_name",
        "current_trl",
        "target_trl",
        "status",
        "product_status",
        "sku",
        "price",
        "cost_price",
        "stock_quantity",
        "reserved_quantity",
        "available_quantity",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "product_code",
        "name",
        "product_serial_num",
        "product_version",
        "bom_version",
        "project_name",
        "lead_engineer",
        "model_number",
        "part_number",
        "sku",
        "company__company_name",
    )
    list_filter = (
        "status",
        "product_status",
        "lifecycle_stage",
        "current_trl",
        "target_trl",
        "is_active",
        "created_at",
        "updated_at",
    )
    autocomplete_fields = (
        "company",
        "product_category",
    )
    readonly_fields = (
        "product_code",
        "stock_quantity",
        "reserved_quantity",
        "available_quantity",
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)

    fieldsets = (
        (
            "Product Information",
            {
                "fields": (
                    "company",
                    "product_category",
                    "product_code",
                    "name",
                    "description",
                    "product_serial_num",
                    "product_version",
                    "bom_version",
                )
            },
        ),
        (
            "Lifecycle Information",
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
            "Technical Specifications",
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
            "Commercial Information",
            {
                "fields": (
                    "sku",
                    "price",
                    "cost_price",
                    "qr_code",
                    "expire_date",
                )
            },
        ),
        (
            "Stock Information",
            {
                "fields": (
                    "stock_quantity",
                    "reserved_quantity",
                    "available_quantity",
                )
            },
        ),
        (
            "Status",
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


@admin.register(ProductComponent)
class ProductComponentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product",
        "component",
        "quantity",
        "unit",
        "is_optional",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "product__product_code",
        "product__name",
        "component__component_name",
        "remarks",
    )
    list_filter = (
        "is_optional",
        "is_active",
        "unit",
        "created_at",
        "updated_at",
    )
    autocomplete_fields = (
        "product",
        "component",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)


@admin.register(ProductRawMaterial)
class ProductRawMaterialAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product",
        "raw_material",
        "quantity",
        "unit",
        "is_optional",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "product__product_code",
        "product__name",
        "raw_material__name",
        "remarks",
    )
    list_filter = (
        "is_optional",
        "is_active",
        "unit",
        "created_at",
        "updated_at",
    )
    autocomplete_fields = (
        "product",
        "raw_material",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)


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
        "entity_name",
        "created_at",
        "updated_at",
    )
    autocomplete_fields = ("company",)
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    ordering = ("company", "entity_name")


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
        "product__product_code",
        "product__name",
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


@admin.register(ProductStockMovement)
class ProductStockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "company",
        "product",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "quantity",
        "remarks",
        "created_at",
    )
    search_fields = (
        "product__product_code",
        "product__name",
        "company__company_name",
        "remarks",
    )
    list_filter = (
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "created_at",
    )
    autocomplete_fields = (
        "company",
        "product",
        "from_warehouse",
        "to_warehouse",
    )
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)


@admin.register(ProductDocument)
class ProductDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product",
        "document_type",
        "title",
        "document",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "product__product_code",
        "product__name",
        "title",
        "description",
    )
    list_filter = (
        "document_type",
        "is_active",
        "created_at",
        "updated_at",
    )
    autocomplete_fields = ("product",)
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)

    fieldsets = (
        (
            "Product Document",
            {
                "fields": (
                    "product",
                    "document_type",
                    "document",
                    "title",
                    "description",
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
