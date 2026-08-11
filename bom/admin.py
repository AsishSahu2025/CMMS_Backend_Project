from django.contrib import admin
from .models import BOM

@admin.register(BOM)
class BOMAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "bom_name",
        "component",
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