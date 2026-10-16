from django.contrib import admin
from .models import RawMaterial, RawMaterialWarehouseStock, RawMaterialStockMovement, RawMaterialUnit, RawMaterialReceipt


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
        # "rack",
        # "shelf",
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
        # "rack",
        # "shelf",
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
class Rawtransaction_numberMaterialStockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "transaction_number",
        "company",
        "raw_material",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "quantity",
        "remarks",
        "created_at",
    )
    list_filter = (
        "company",
        "movement_type",
        "from_warehouse",
        "to_warehouse",
        "created_at",
    )
    search_fields = (
        "raw_material__name",
        "raw_material__code",
        "raw_material__material_type",
        "company__company_name",
        "remarks",
    )
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)



@admin.register(RawMaterialUnit)
class RawMaterialUnitAdmin(admin.ModelAdmin):
    list_display = ("id","unit_code","quantity","shelf","rack","quantity_unit","unit_cost","status","raw_material","warehouse_stock","created_at","updated_at")



@admin.register(RawMaterialReceipt)
class RawMaterialReceipt(admin.ModelAdmin):
    list_display = ("id","receipt_number","raw_material","warehouse_stock","company","supplier","quantity_received","created_by")