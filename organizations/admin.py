from django.contrib import admin
from .models import Company, Engineer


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


@admin.register(Engineer)
class EngineerAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
        "profile_photo",
        "password",
        "engineer_type",
        "company",
        "service_provider",
        "phone",
        "email",
        "is_active",
        "created_at",
    )

    list_filter = (
        "engineer_type",
        "company",
        "service_provider",
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "phone",
        "email",
        "company__company_name",
        "service_provider__name",
    )

    list_select_related = (
        "company",
        "service_provider",
    )

    ordering = ("-created_at",)

    readonly_fields = ("created_at",)

    list_per_page = 25