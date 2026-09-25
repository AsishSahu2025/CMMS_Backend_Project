from django.contrib import admin
from .models import InventoryProduct


@admin.register(InventoryProduct)
class InventoryProductAdmin(admin.ModelAdmin):

    # =======================================================
    #                    LIST DISPLAY
    # =======================================================
    list_display = (
        "id",
        "product",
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

    # =======================================================
    #                      FILTERS
    # =======================================================
    list_filter = (
        "status",
        "is_active",
        "category",
        "supplier",
        "company",
        "created_at",
    )

    # =======================================================
    #                       SEARCH
    # =======================================================
    search_fields = (
        "product__name",
        "sku",
        "description",
    )

    # =======================================================
    #                  READ-ONLY FIELDS
    # =======================================================
    readonly_fields = (
        "created_at",
        "updated_at",
        "available_quantity",
    )

    # =======================================================
    #                    PAGINATION
    # =======================================================
    list_per_page = 20

    # =======================================================
    #                       ORDERING
    # =======================================================
    ordering = ("-created_at",)

    # =======================================================
    #                      FIELDSETS
    # =======================================================
    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "company",
                    "product",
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
