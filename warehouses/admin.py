from django.contrib import admin
from .models import Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "name",
        "warehouse_type",
        "address",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "address",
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
