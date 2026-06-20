from django.contrib import admin
from .models import (
    AssetCategory,
    Asset,
    AssetDocument,
    AssetImage,
    AssetStatusHistory,
)


@admin.register(AssetCategory)
class AssetCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "description",
    )

    ordering = ("name",)

    readonly_fields = (
        "created_at",
    )


class AssetDocumentInline(admin.TabularInline):
    model = AssetDocument
    extra = 0


class AssetImageInline(admin.TabularInline):
    model = AssetImage
    extra = 0


class AssetStatusHistoryInline(admin.TabularInline):
    model = AssetStatusHistory
    extra = 0
    readonly_fields = (
        "old_status",
        "new_status",
        "remarks",
        "changed_at",
    )

    can_delete = False


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "asset_code",
        "name",
        "category",
        "location",
        "manufacturer",
        "criticality",
        "status",
        "is_active",
        "created_at",
    )

    list_filter = (
        "category",
        "criticality",
        "status",
        "is_active",
        "created_at",
    )

    search_fields = (
        "asset_code",
        "name",
        "serial_number",
        "manufacturer",
        "model_number",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "name",
    )

    inlines = [
        AssetDocumentInline,
        AssetImageInline,
        AssetStatusHistoryInline,
    ]


@admin.register(AssetDocument)
class AssetDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "asset",
        "uploaded_at",
    )

    list_filter = (
        "uploaded_at",
    )

    search_fields = (
        "title",
        "asset__asset_code",
        "asset__name",
    )

    readonly_fields = (
        "uploaded_at",
    )

    ordering = (
        "-uploaded_at",
    )


@admin.register(AssetImage)
class AssetImageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "asset",
        "uploaded_at",
    )

    list_filter = (
        "uploaded_at",
    )

    search_fields = (
        "asset__asset_code",
        "asset__name",
    )

    readonly_fields = (
        "uploaded_at",
    )

    ordering = (
        "-uploaded_at",
    )


@admin.register(AssetStatusHistory)
class AssetStatusHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "asset",
        "old_status",
        "new_status",
        "changed_at",
    )

    list_filter = (
        "old_status",
        "new_status",
        "changed_at",
    )

    search_fields = (
        "asset__asset_code",
        "asset__name",
    )

    readonly_fields = (
        "changed_at",
    )

    ordering = (
        "-changed_at",
    )