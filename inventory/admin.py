from django.contrib import admin
from .models import InventoryProduct


@admin.register(InventoryProduct)
class InventoryProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "sku",
        "company",
        "category",
        "supplier",
        "stock_quantity",
        "reserved_quantity",
        "available_quantity",
        "price",
        "status",
        "is_active",
        "created_at",
    )

    list_filter = (
        "status",
        "is_active",
        "category",
        "supplier",
        "company",
        "created_at",
    )

    search_fields = (
        "name",
        "sku",
        "description",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "available_quantity",
    )

    list_per_page = 20

    ordering = ("-created_at",)

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "company",
                    "product",
                    "name",
                    "sku",
                    "description",
                    "category",
                    "supplier",
                )
            },
        ),
        (
            "Pricing",
            {
                "fields": (
                    "price",
                    "cost_price",
                )
            },
        ),
        (
            "Stock",
            {
                "fields": (
                    "stock_quantity",
                    "reserved_quantity",
                    "available_quantity",
                    "status",
                )
            },
        ),
        (
            "Other",
            {
                "fields": (
                    "image",
                    "qr_code",
                    "expire_date",
                    "is_active",
                )
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )
