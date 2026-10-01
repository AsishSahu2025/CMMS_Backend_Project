from django.contrib import admin
from .models import (
    Warehouse,
    WarehouseDepartment,
    WarehouseType,
    WarehouseDocument,
    Rack,
    Shelf,
    Bin,
)


# =======================================================
#                  WAREHOUSE TYPE ADMIN
# =======================================================
@admin.register(WarehouseType)
class WarehouseTypeAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "name",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "description",
        "company__company_name",
    )

    list_filter = (
        "company",
        "is_active",
        "created_at",
        "updated_at",
    )

    ordering = ("name",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )


# =======================================================
#                    WAREHOUSE ADMIN
# =======================================================
@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "name",
        "code",
        "warehouse_type",
        "status",
        "city",
        "state",
        "storage_capacity",
        "current_utilization",
        "number_of_racks",
        "number_of_bins",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "address",
        "city",
        "district",
        "state",
        "pin_code",
        "manager_name",
        "manager_mobile",
        "warehouse_type__name",
        "company__company_name",
    )

    list_filter = (
        "warehouse_type",
        "status",
        "is_active",
        "issue_method",
        "batch_tracking",
        "serial_tracking",
        "lot_tracking",
        "minimum_stock_control",
        "reorder_control",
        "negative_stock_allowed",
        "receiving_enabled",
        "dispatch_enabled",
        "warehouse_transfer_enabled",
        "customer_dispatch_enabled",
        "return_receiving_enabled",
        "manufacturing_issue_enabled",
        "created_at",
        "updated_at",
        "company",
    )

    ordering = ("-created_at",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    autocomplete_fields = (
        "company",
        "warehouse_type",
        "parent_warehouse",
    )


# =======================================================
#              WAREHOUSE DOCUMENT ADMIN
# =======================================================
@admin.register(WarehouseDocument)
class WarehouseDocumentAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "warehouse",
        "document_type",
        "document",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "warehouse__name",
        "warehouse__code",
        "description",
    )

    list_filter = (
        "document_type",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    autocomplete_fields = ("warehouse",)


# =======================================================
#              WAREHOUSE DEPARTMENT ADMIN
# =======================================================
@admin.register(WarehouseDepartment)
class WarehouseDepartmentAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "warehouse",
        "name",
        "code",
        "photo",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "description",
        "warehouse__name",
        "warehouse__code",
    )

    list_filter = (
        "warehouse",
        "is_active",
        "created_at",
        "updated_at",
    )

    ordering = (
        "warehouse",
        "name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    autocomplete_fields = ("warehouse",)


# =======================================================
#                       RACK ADMIN
# =======================================================
@admin.register(Rack)
class RackAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "warehouse",
        "department",
        "name",
        "code",
        "photo",
        "capacity",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "description",
        "warehouse__name",
        "warehouse__code",
        "department__name",
        "company__company_name",
    )

    list_filter = (
        "company",
        "warehouse",
        "department",
        "is_active",
        "created_at",
        "updated_at",
    )

    ordering = (
        "warehouse",
        "name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    autocomplete_fields = (
        "company",
        "warehouse",
        "department",
    )


# =======================================================
#                       SHELF ADMIN
# =======================================================
@admin.register(Shelf)
class ShelfAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "rack",
        "name",
        "code",
        "photo",
        "capacity",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "description",
        "rack__name",
        "rack__code",
        "company__company_name",
    )

    list_filter = (
        "company",
        "rack",
        "is_active",
        "created_at",
        "updated_at",
    )

    ordering = (
        "rack",
        "name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    autocomplete_fields = (
        "company",
        "rack",
    )


# =======================================================
#                       BIN ADMIN
# =======================================================
@admin.register(Bin)
class BinAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "shelf",
        "name",
        "code",
        "photo",
        "capacity",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "description",
        "shelf__name",
        "shelf__code",
        "shelf__rack__name",
        "shelf__rack__code",
        "company__company_name",
    )

    list_filter = (
        "company",
        "shelf",
        "is_active",
        "created_at",
        "updated_at",
    )

    ordering = (
        "shelf",
        "name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    autocomplete_fields = (
        "company",
        "shelf",
    )
