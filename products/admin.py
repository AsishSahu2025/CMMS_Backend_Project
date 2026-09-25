from django.contrib import admin
from .models import ProductCategory, Product, SequenceGenerator


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "category_name", "company", "is_active")
    search_fields = ("category_name", "company__company_name")
    list_filter = ("is_active", "company")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "product_uid",
        "product_category",
        "warehouse",
        "company",
        "lead_engineer",
        "design_owner",
    )
    search_fields = (
        "name",
        "product_uid",
        "warehouse__name",
        "company__company_name",
    )
    list_filter = (
        "company",
        "warehouse",
        "product_category",
        "status",
        "product_status",
    )


@admin.register(SequenceGenerator)
class SequenceGeneratorAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "company",
        "entity_name",
        "next_sequence",
        "created_at",
        "updated_at",
    ]
    search_fields = ("company__company_name", "entity_name")
    list_filter = ("entity_name", "company")