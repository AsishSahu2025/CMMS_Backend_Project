from django.contrib import admin
from .models import ProductCategory, Product, SequenceGenerator


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "category_name", "company", "is_active")
    search_fields = ("category_name","company")
    
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "product_uid", "product_category", "company", "lead_engineer", "design_owner")
    search_fields = ("name", "product_uid")

@admin.register(SequenceGenerator)
class SequenceGenerator(admin.ModelAdmin):
    list_display = ["id","company","entity_name", "next_sequence", "created_at", "updated_at"]