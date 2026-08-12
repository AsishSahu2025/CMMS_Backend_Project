from django.contrib import admin
from .models import BOM


@admin.register(BOM)
class BOMAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "bom_name",
        "component",
        "product_name",
        "part_number",
        "manufacturer",
        "quantity",
        "unit",
        "unit_cost",
        "supplier",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "unit",
        "manufacturer",
        "supplier",
    )

    search_fields = (
        "bom_name",
        "component__component_name",
        "component__product__name",
        "part_number",
        "manufacturer",
        "supplier",
    )

    autocomplete_fields = (
        "component",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "bom_name",
    )

    def product_name(self, obj):
        return obj.component.product.name

    product_name.short_description = "Product"