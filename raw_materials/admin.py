from django.contrib import admin
from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
    RawMaterialUnit,
    RawMaterialReceipt,
)


@admin.register(RawMaterial)
class RawMaterialAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "code",
        "name",
        "material_type",
        "grade",
        "unit",
        "supplier",
        "stock_quantity",
        "available_quantity",
        "photo",
        "remarks",
        "is_active",
        "created_at",
    )
    list_filter = (
        "company",
        "material_type",
        "unit",
        "batch_tracking",
        "expiry_tracking",
        "is_active",
        "created_at",
    )
    search_fields = (
        "code",
        "name",
        "material_type",
        "grade",
        "manufacturer",
        "part_number",
        "supplier",
        "description",
        "company__company_name",
    )
    readonly_fields = (
        "code",
        "stock_quantity",
        "reserved_quantity",
        "available_quantity",
        "created_at",
        "updated_at",
    )
    ordering = ("name",)


@admin.register(RawMaterialWarehouseStock)
class RawMaterialWarehouseStockAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "raw_material",
        "warehouse",
        "department",
        "quantity",
        "unit_cost",
        "total_cost",
        "reserved_quantity",
        "available_quantity",
        "reorder_level",
        "maximum_stock_level",
        "is_stock_low",
        "created_at",
    )
    list_filter = (
        "warehouse",
        "department",
        "created_at",
    )
    search_fields = (
        "raw_material__name",
        "raw_material__code",
        "raw_material__material_type",
        "warehouse__name",
    )
    readonly_fields = (
        "total_cost",
        "available_quantity",
        "is_stock_low",
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)


@admin.register(RawMaterialStockMovement)
class RawMaterialStockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "transaction_number",
        "company",
        "raw_material",
        "movement_type",
        "status",
        "from_warehouse",
        "to_warehouse",
        "supplier",
        "batch_number",
        "quantity",
        "transaction_date",
        "created_at",
    )
    list_filter = (
        "company",
        "movement_type",
        "status",
        "from_warehouse",
        "to_warehouse",
        "transaction_date",
        "created_at",
    )
    search_fields = (
        "transaction_number",
        "raw_material__name",
        "raw_material__code",
        "batch_number",
        "po_number",
        "invoice_number",
        "remarks",
        "company__company_name",
    )
    readonly_fields = ("transaction_number", "created_at", "updated_at")
    ordering = ("-created_at",)
    filter_horizontal = ("units",)


@admin.register(RawMaterialUnit)
class RawMaterialUnitAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "unit_code",
        "raw_material",
        "status",
        "quantity",
        "quantity_unit",
        "unit_cost",
        "warehouse_stock",
        "rack",
        "shelf",
        "receipt",
        "receipt_batch_number",   # ← helpful
        "created_at",
        "updated_at",
    )
    list_filter = (
        "status",
        "raw_material",
        "warehouse_stock__warehouse",
        "created_at",
    )
    search_fields = (
        "unit_code",
        "raw_material__name",
        "raw_material__code",
        "receipt__receipt_number",
        "receipt__batch_number",
    )
    readonly_fields = ("unit_code", "created_at", "updated_at")
    autocomplete_fields = ("raw_material", "warehouse_stock", "receipt", "rack", "shelf")
    ordering = ("-created_at",)

    @admin.display(description="Batch No")
    def receipt_batch_number(self, obj):
        if obj.receipt_id and obj.receipt.batch_number:
            return obj.receipt.batch_number
        return "—"


@admin.register(RawMaterialReceipt)
class RawMaterialReceiptAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "receipt_number",
        "raw_material",
        "warehouse_stock",
        "company",
        "supplier",
        "batch_number",          # ← important
        "quantity_received",
        "unit_cost",
        "transaction_date",
        "created_by",
        "created_at",
    )
    list_filter = (
        "company",
        "raw_material",
        "transaction_date",
        "created_at",
    )
    search_fields = (
        "receipt_number",
        "batch_number",
        "po_number",
        "invoice_number",
        "supplier",
        "raw_material__name",
        "raw_material__code",
    )
    readonly_fields = ("receipt_number", "created_at")
    autocomplete_fields = ("raw_material", "warehouse_stock", "created_by")
    ordering = ("-created_at",)