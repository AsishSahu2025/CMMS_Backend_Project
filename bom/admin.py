from django.contrib import admin

from .models import ProductRawMaterialBOM


@admin.register(ProductRawMaterialBOM)
class ProductRawMaterialBOMAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "bom_name",
        "product",
        "component",
        "raw_material",
        "unit_cost",
        "total_price",
        "supplier",
        "lead_time",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
        "product",
        "component",
        "raw_material",
        "created_at",
    )

    search_fields = (
        "bom_name",
        "part_number",
        "manufacturer",
        "supplier",
        "product__name",
        "product__product_code",
        "component__component_name",
        "component__component_code",
        "raw_material__name",
        "raw_material__code",
    )

    readonly_fields = (
        "unit_cost",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    list_per_page = 25
