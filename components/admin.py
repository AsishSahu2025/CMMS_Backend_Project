from django.contrib import admin

from .models import (
    ComponentCategory,
    Component,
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
    list_filter = (
        "company",
        "is_active",
    )
    search_fields = (
        "name",
        "code",
        "description",
    )
    readonly_fields = (
        "code",
        "created_at",
        "updated_at",
    )


@admin.register(Component)
class ComponentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "company",
        "category",
        "component_name",
        "component_code",
        "part_number",
        "manufacturer",
        "unit_of_measure",
        "priority",
        "status",
        "target_completion",
        "is_active",
        "created_at",
    )
    list_filter = (
        "company",
        "category",
        "unit_of_measure",
        "priority",
        "status",
        "is_active",
    )
    search_fields = (
        "component_name",
        "component_code",
        "part_number",
        "manufacturer",
        "model_number",
        "description",
        "responsible_engineer",
    )
    readonly_fields = (
        "component_code",
        "created_at",
        "updated_at",
    )
    autocomplete_fields = (
        "company",
        "category",
    )


@admin.register(ComponentDocument)
class ComponentDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "component",
        "document_type",
        "title",
        "is_active",
        "created_at",
        "updated_at",
    )
    list_filter = (
        "document_type",
        "is_active",
    )
    search_fields = (
        "component__component_name",
        "component__component_code",
        "title",
        "description",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    autocomplete_fields = ("component",)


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
        "reorder_level",
        "maximum_stock_level",
        "is_stock_low",
        "created_at",
        "updated_at",
    )
    list_filter = (
        "warehouse",
        "department",
        "rack",
        "shelf",
    )
    search_fields = (
        "component__component_name",
        "component__component_code",
        "warehouse__name",
    )
    readonly_fields = (
        "available_quantity",
        "is_stock_low",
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
        "created_at",
    )
    list_filter = (
        "company",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
    )
    search_fields = (
        "component__component_name",
        "component__component_code",
        "remarks",
    )
    readonly_fields = ("created_at",)
    autocomplete_fields = (
        "company",
        "component",
        "from_warehouse",
        "to_warehouse",
    )
