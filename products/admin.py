from django.contrib import admin
from .models import *

# Register your models here.
@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ["category_name","description","created_at","updated_at","company"]