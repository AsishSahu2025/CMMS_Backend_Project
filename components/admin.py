from django.contrib import admin

from .models import (
    Component,
    ComponentCategory,
    ComponentDocument,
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
        "component_code",
        "component_name",
        "category",
        "part_number",
        "manufacturer",
        "model_number",
        "unit_of_measure",
        "priority",
        "status",
        "target_completion",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "component_code",
        "component_name",
        "part_number",
        "manufacturer",
        "model_number",
        "description",
        "company__company_name",
    )
    list_filter = (
        "category",
        "unit_of_measure",
        "priority",
        "status",
        "is_active",
        "created_at",
    )
    autocomplete_fields = (
        "company",
        "category",
    )
    readonly_fields = (
        "component_code",
        "created_at",
        "updated_at",
    )
    ordering = ("component_name",)


@admin.register(ComponentDocument)
class ComponentDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "component",
        "document_type",
        "title",
        "document",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "component__component_code",
        "component__component_name",
        "title",
        "description",
    )
    list_filter = (
        "document_type",
        "is_active",
        "created_at",
    )
    autocomplete_fields = ("component",)
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)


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
        "available_quantity_display",
        "reorder_level",
        "maximum_stock_level",
        "stock_status",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "component__component_code",
        "component__component_name",
        "warehouse__name",
    )
    list_filter = (
        "warehouse",
        "department",
        "created_at",
    )
    autocomplete_fields = (
        "component",
        "warehouse",
        "department",
        "rack",
        "shelf",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)

    @admin.display(description="Available Quantity")
    def available_quantity_display(self, obj):
        return obj.available_quantity

    @admin.display(description="Stock Status")
    def stock_status(self, obj):
        if obj.is_stock_low:
            return "LOW"
        return "AVAILABLE"


@admin.register(ComponentStockMovement)
class ComponentStockMovementAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "component",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "quantity",
        "unit",
        "batch_number",
        "reference_number",
        "transaction_date",
        "created_at",
    )

    list_filter = (
        "movement_type",
        "transaction_date",
        "from_warehouse",
        "to_warehouse",
    )

    search_fields = (
        "component__component_name",
        "component__component_code",
        "batch_number",
        "reference_number",
    )

    readonly_fields = (
        "batch_number",
        "created_at",
    )

    fieldsets = (
        (
            "Movement Information",
            {
                "fields": (
                    "company",
                    "component",
                    "movement_type",
                    "from_warehouse",
                    "to_warehouse",
                    "quantity",
                    "unit",
                )
            },
        ),
        (
            "Tracking Information",
            {
                "fields": (
                    "batch_number",
                    "reference_number",
                )
            },
        ),
        (
            "Transaction Information",
            {
                "fields": (
                    "transaction_date",
                    "remarks",
                    "created_at",
                )
            },
        ),
    )
