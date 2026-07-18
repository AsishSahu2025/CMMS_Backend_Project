from django.contrib import admin
from .models import BOM, BOMItem


# ============================================================
#                    BOM ITEM INLINE
# ============================================================
class BOMItemInline(admin.TabularInline):
    model = BOMItem
    extra = 1

    fields = (
        "sequence",
        "component",
        "part_number",
        "manufacturer",
        "quantity",
        "unit",
        "unit_cost",
        "supplier",
        "lead_time",
        "remarks",
    )

    autocomplete_fields = ("component",)


# ============================================================
#                         BOM ADMIN
# ============================================================
@admin.register(BOM)
class BOMAdmin(admin.ModelAdmin):

    list_display = (
        "bom_code",
        "bom_name",
        "product",
        "company",
        "version",
        "status",
        "is_active",
        "created_at",
    )

    list_filter = (
        "status",
        "is_active",
        "company",
        "created_at",
    )

    search_fields = (
        "bom_code",
        "bom_name",
        "product__product_name",
        "version",
        "description",
    )

    ordering = ("-created_at",)

    readonly_fields = (
        "bom_code",
        "created_at",
        "updated_at",
    )

    autocomplete_fields = (
        "company",
        "product",
    )

    inlines = [BOMItemInline]


# ============================================================
#                      BOM ITEM ADMIN
# ============================================================
@admin.register(BOMItem)
class BOMItemAdmin(admin.ModelAdmin):

    list_display = (
        "bom",
        "sequence",
        "component",
        "part_number",
        "manufacturer",
        "quantity",
        "unit",
        "unit_cost",
        "get_total_cost",
        "supplier",
        "lead_time",
    )

    list_filter = (
        "unit",
        "manufacturer",
        "supplier",
        "bom__company",
    )

    search_fields = (
        "bom__bom_code",
        "component__component_name",
        "component__component_code",
        "part_number",
        "manufacturer",
        "supplier",
    )

    ordering = (
        "bom",
        "sequence",
    )

    readonly_fields = (
        "get_total_cost",
    )

    autocomplete_fields = (
        "bom",
        "component",
    )

    fieldsets = (
        (
            "BOM Information",
            {
                "fields": (
                    "bom",
                    "component",
                    "sequence",
                )
            },
        ),
        (
            "Part Information",
            {
                "fields": (
                    "part_number",
                    "manufacturer",
                    "description",
                )
            },
        ),
        (
            "Quantity & Cost",
            {
                "fields": (
                    "quantity",
                    "unit",
                    "unit_cost",
                    "get_total_cost",
                )
            },
        ),
        (
            "Procurement",
            {
                "fields": (
                    "supplier",
                    "lead_time",
                    "remarks",
                )
            },
        ),
    )

    @admin.display(description="Total Cost")
    def get_total_cost(self, obj):
        return obj.total_cost