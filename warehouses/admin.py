from django.contrib import admin
from .models import Warehouse, WarehouseDepartment, WarehouseType, Rack, Shelf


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
        "address",
        "capacity",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "address",
        "warehouse_type__name",
        "company__company_name",
    )

    list_filter = (
        "warehouse_type",
        "is_active",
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
    )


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
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "code",
        "description",
        "warehouse__name",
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
