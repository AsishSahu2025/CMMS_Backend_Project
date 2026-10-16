from django.contrib import admin
from django.utils.html import format_html
from .models import (
    ComponentCategory,
    Component,
    ComponentDocument,
    ComponentWarehouseStock,
    ComponentSerial,
    ComponentStockMovement,
)


@admin.register(ComponentCategory)
class ComponentCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "company", "is_active", "created_at")
    list_filter = ("is_active", "company", "created_at")
    search_fields = ("name", "code", "description")
    readonly_fields = ("code", "created_at", "updated_at")
    ordering = ("name",)

    fieldsets = (
        (None, {"fields": ("company", "name", "code", "description", "is_active")}),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )


class ComponentDocumentInline(admin.TabularInline):
    model = ComponentDocument
    extra = 1
    fields = ("document_type", "title", "document", "is_active")
    readonly_fields = ()


@admin.register(Component)
class ComponentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "component_code",
        "component_name",
        "category",
        "manufacturer",
        "status",
        "is_active",
        "company",
        "created_at",
    )
    list_filter = (
        "status",
        "is_active",
        "category",
        "company",
        "manufacturer",
        "created_at",
    )
    search_fields = (
        "component_name",
        "component_code",
        "part_number",
        "manufacturer",
        "model_number",
        "device",
    )
    readonly_fields = ("component_code", "created_at", "updated_at")
    ordering = ("component_name",)
    inlines = [ComponentDocumentInline]

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "company",
                    "category",
                    "component_name",
                    "component_code",
                    "status",
                    "is_active",
                )
            },
        ),
        (
            "Technical Details",
            {
                "fields": (
                    "part_number",
                    "manufacturer",
                    "model_number",
                    "device",
                    "target_spec_rating",
                    "responsible_engineer",
                    "description",
                )
            },
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )


@admin.register(ComponentDocument)
class ComponentDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "component",
        "document_type",
        "is_active",
        "created_at",
    )
    list_filter = ("document_type", "is_active", "created_at")
    search_fields = ("title", "component__component_name", "component__component_code")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "component",
                    "document_type",
                    "title",
                    "document",
                    "is_active",
                )
            },
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )


@admin.register(ComponentWarehouseStock)
class ComponentWarehouseStockAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "component",
        "warehouse",
        "quantity",
        "reserved_quantity",
        "available_quantity_display",
        "unit_of_measure",
        "reorder_level",
        "is_stock_low_display",
        "department",
        "rack",
        "shelf",
        "is_active",
    )
    list_filter = (
        "unit_of_measure",
        "warehouse",
        "department",
        "component__company",
    )
    search_fields = (
        "component__component_name",
        "component__component_code",
        "warehouse__name",
    )
    readonly_fields = ("created_at", "updated_at", "available_quantity_display")
    ordering = ("-created_at",)

    fieldsets = (
        (
            None,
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
            "Stock Details",
            {
                "fields": (
                    "quantity",
                    "reserved_quantity",
                    "available_quantity_display",
                    "unit_of_measure",
                    "reorder_level",
                    "maximum_stock_level",
                )
            },
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def available_quantity_display(self, obj):
        return obj.available_quantity

    available_quantity_display.short_description = "Available Qty"

    def is_stock_low_display(self, obj):
        if obj.is_stock_low:
            return format_html(
                '<span style="color: red; font-weight: bold;">Low Stock</span>'
            )
        return format_html('<span style="color: green;">OK</span>')

    is_stock_low_display.short_description = "Stock Status"


@admin.register(ComponentSerial)
class ComponentSerialAdmin(admin.ModelAdmin):
    list_display = (
        "serial_number",
        "component",
        "warehouse",
        "status",
        "batch_number",
        "received_date",
        "is_active",
        "company",
    )
    list_filter = (
        "status",
        "is_active",
        "warehouse",
        "company",
        "received_date",
    )
    search_fields = (
        "serial_number",
        "component__component_name",
        "component__component_code",
        "batch_number",
    )
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
    list_editable = ("status", "is_active")

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "company",
                    "component",
                    "serial_number",
                    "status",
                    "is_active",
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
            "Additional Info",
            {
                "fields": (
                    "stock_movement",
                    "batch_number",
                    "received_date",
                )
            },
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )


@admin.register(ComponentStockMovement)
class ComponentStockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "reference_number",
        "component",
        "movement_type",
        "quantity",
        "supplier",
        "po_number",
        "invoice_number",
        "from_warehouse",
        "to_warehouse",
        "batch_number",
        "transaction_date",
        "company",
    )
    list_filter = (
        "movement_type",
        "company",
        "transaction_date",
        "from_warehouse",
        "to_warehouse",
    )
    search_fields = (
        "reference_number",
        "batch_number",
        "component__component_name",
        "component__component_code",
        "remarks",
    )
    readonly_fields = (
        "batch_number",
        "reference_number",
        "created_at",
    )
    ordering = ("-transaction_date",)
    date_hierarchy = "transaction_date"

    fieldsets = (
        (
            "Movement Info",
            {
                "fields": (
                    "company",
                    "component",
                    "movement_type",
                    "quantity",
                    "transaction_date",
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
            "Reference",
            {
                "fields": (
                    "batch_number",
                    "reference_number",
                    "remarks",
                )
            },
        ),
        ("Timestamps", {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def has_change_permission(self, request, obj=None):
        # Prevent editing after creation (stock + serials already updated)
        if obj:
            return False
        return super().has_change_permission(request, obj)
