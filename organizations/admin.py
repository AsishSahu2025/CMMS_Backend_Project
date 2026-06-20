from django.contrib import admin
from .models import (
    Organization,
    Plant,
    Section,
    Location,
)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "contact_person",
        "contact_number",
        "email",
        "is_active",
        "created_at",
    )
    list_filter = (
        "is_active",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
        "contact_person",
        "contact_number",
        "email",
    )
    ordering = ("name",)
    readonly_fields = ("created_at",)


@admin.register(Plant)
class PlantAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "organization",
        "is_active",
        "created_at",
    )
    list_filter = (
        "organization",
        "is_active",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
        "organization__name",
    )
    ordering = ("name",)
    readonly_fields = ("created_at",)


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "plant",
        "is_active",
        "created_at",
    )
    list_filter = (
        "plant",
        "is_active",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
        "plant__name",
        "plant__organization__name",
    )
    ordering = ("name",)
    readonly_fields = ("created_at",)


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "section",
        "is_active",
        "created_at",
    )
    list_filter = (
        "section",
        "is_active",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
        "section__name",
        "section__plant__name",
    )
    ordering = ("name",)
    readonly_fields = ("created_at",)