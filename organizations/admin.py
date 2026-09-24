from django.contrib import admin
from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "company_name",
        "email",
        "password",
        "phone",
        "reset_otp",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "company_name",
        "email",
        "phone",
    )

    list_filter = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "company_name",
    )