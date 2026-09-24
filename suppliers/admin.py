from django.contrib import admin
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company",
        "name",
        "email",
        "phone",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "name",
        "email",
        "phone",
        "company__company_name",
    )

    list_filter = (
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
