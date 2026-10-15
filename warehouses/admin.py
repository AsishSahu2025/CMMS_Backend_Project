from django.contrib import admin
from django.utils.html import format_html
from .models import (
    WarehouseType,
    Warehouse,
    WarehouseDocument,
    WarehouseDepartment,
    Rack,
    Shelf,
    Bin,
)


# ==========================================================
#                       WAREHOUSE TYPE
# ==========================================================
@admin.register(WarehouseType)
class WarehouseTypeAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company", "is_active", "created_at", "updated_at")
    list_filter = ("is_active", "company", "created_at")
    search_fields = ("name", "description", "company__name")
    list_editable = ("is_active",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name",)

    fieldsets = (
        (None, {
            "fields": ("company", "name", "description", "is_active")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )


# ==========================================================
#                  WAREHOUSE DOCUMENT (INLINE)
# ==========================================================
class WarehouseDocumentInline(admin.TabularInline):
    model = WarehouseDocument
    extra = 0
    fields = ("document_type", "document", "description", "is_active")
    readonly_fields = ("created_at", "updated_at")
    show_change_link = True


# ==========================================================
#              WAREHOUSE DEPARTMENT (INLINE)
# ==========================================================
class WarehouseDepartmentInline(admin.TabularInline):
    model = WarehouseDepartment
    extra = 0
    fields = ("name", "code", "description", "photo", "is_active")
    readonly_fields = ("code",)
    show_change_link = True


# ==========================================================
#                       WAREHOUSE
# ==========================================================
@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "company",
        "warehouse_type",
        "status",
        "city",
        "state",
        "is_active",
        "created_at",
    )
    list_filter = (
        "status",
        "is_active",
        "company",
        "warehouse_type",
        "issue_method",
        "batch_tracking",
        "serial_tracking",
        "lot_tracking",
        "city",
        "state",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
        "business_unit",
        "city",
        "district",
        "state",
        "pin_code",
        "manager_name",
        "manager_employee_id",
        "manager_mobile",
        "manager_email",
        "company__name",
    )
    list_editable = ("status", "is_active")
    readonly_fields = ("code", "created_at", "updated_at", "current_utilization")
    ordering = ("-created_at",)
    autocomplete_fields = ("company", "warehouse_type")
    inlines = [WarehouseDocumentInline, WarehouseDepartmentInline]

    fieldsets = (
        ("Basic Information", {
            "fields": (
                "company",
                "warehouse_type",
                "name",
                "code",
                "status",
                "business_unit",
                "is_active",
            )
        }),
        ("Address & Location", {
            "fields": (
                "address",
                "city",
                "district",
                "state",
                "pin_code",
                "country",
                "latitude",
                "longitude",
                "geofence_radius",
            )
        }),
        ("Manager & Contact", {
            "fields": (
                "manager_name",
                "manager_employee_id",
                "manager_mobile",
                "manager_email",
                "alternate_contact_name",
                "alternate_contact_mobile",
            )
        }),
        ("Capacity & Infrastructure", {
            "fields": (
                "total_area",
                "storage_capacity",
                "current_utilization",
                "number_of_racks",
                "number_of_bins",
            )
        }),
        ("Inventory Settings", {
            "fields": (
                "inventory_categories_allowed",
                "batch_tracking",
                "serial_tracking",
                "lot_tracking",
                "issue_method",
                "minimum_stock_control",
                "reorder_control",
                "negative_stock_allowed",
            )
        }),
        ("Operations Enabled", {
            "fields": (
                "receiving_enabled",
                "dispatch_enabled",
                "warehouse_transfer_enabled",
                "customer_dispatch_enabled",
                "return_receiving_enabled",
                "manufacturing_issue_enabled",
            )
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )


# ==========================================================
#                  WAREHOUSE DOCUMENT
# ==========================================================
@admin.register(WarehouseDocument)
class WarehouseDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "warehouse",
        "document_type",
        "document_link",
        "is_active",
        "created_at",
    )
    list_filter = ("document_type", "is_active", "created_at")
    search_fields = ("warehouse__name", "warehouse__code", "description")
    list_editable = ("is_active",)
    readonly_fields = ("created_at", "updated_at")
    autocomplete_fields = ("warehouse",)
    ordering = ("-created_at",)

    def document_link(self, obj):
        if obj.document:
            return format_html(
                '<a href="{}" target="_blank">View File</a>',
                obj.document.url
            )
        return "—"
    document_link.short_description = "Document"


# ==========================================================
#              WAREHOUSE DEPARTMENT / ZONE
# ==========================================================
@admin.register(WarehouseDepartment)
class WarehouseDepartmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "warehouse",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "warehouse__company", "created_at")
    search_fields = ("name", "code", "description", "warehouse__name", "warehouse__code")
    list_editable = ("is_active",)
    readonly_fields = ("code", "created_at", "updated_at")
    autocomplete_fields = ("warehouse",)
    ordering = ("name",)

    fieldsets = (
        (None, {
            "fields": ("warehouse", "name", "code", "description", "photo", "is_active")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )


# ==========================================================
#                           RACK
# ==========================================================
@admin.register(Rack)
class RackAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "warehouse",
        "department",
        "capacity",
        "occupied_display",
        "available_capacity_display",
        "is_full_display",
        "is_active",
        "created_at",
    )
    list_filter = (
        "is_active",
        "company",
        "warehouse",
        "department",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
        "description",
        "warehouse__name",
        "warehouse__code",
        "department__name",
    )
    list_editable = ("is_active",)
    readonly_fields = (
        "code",
        "created_at",
        "updated_at",
        "occupied_display",
        "available_capacity_display",
        "is_full_display",
    )
    autocomplete_fields = ("company", "warehouse", "department")
    ordering = ("name",)

    fieldsets = (
        (None, {
            "fields": (
                "company",
                "warehouse",
                "department",
                "name",
                "code",
                "description",
                "photo",
                "capacity",
                "is_active",
            )
        }),
        ("Capacity Info", {
            "fields": (
                "occupied_display",
                "available_capacity_display",
                "is_full_display",
            )
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )

    def occupied_display(self, obj):
        return obj.occupied
    occupied_display.short_description = "Occupied"

    def available_capacity_display(self, obj):
        return obj.available_capacity
    available_capacity_display.short_description = "Available"

    def is_full_display(self, obj):
        if obj.is_full:
            return format_html('<span style="color: red; font-weight: bold;">Full</span>')
        return format_html('<span style="color: green;">Available</span>')
    is_full_display.short_description = "Status"


# ==========================================================
#                           SHELF
# ==========================================================
@admin.register(Shelf)
class ShelfAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "rack",
        "capacity",
        "occupied_display",
        "available_capacity_display",
        "is_full_display",
        "is_active",
        "created_at",
    )
    list_filter = (
        "is_active",
        "company",
        "rack__warehouse",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
        "description",
        "rack__name",
        "rack__code",
        "rack__warehouse__name",
    )
    list_editable = ("is_active",)
    readonly_fields = (
        "code",
        "created_at",
        "updated_at",
        "occupied_display",
        "available_capacity_display",
        "is_full_display",
    )
    autocomplete_fields = ("company", "rack")
    ordering = ("name",)

    fieldsets = (
        (None, {
            "fields": (
                "company",
                "rack",
                "name",
                "code",
                "description",
                "photo",
                "capacity",
                "is_active",
            )
        }),
        ("Capacity Info", {
            "fields": (
                "occupied_display",
                "available_capacity_display",
                "is_full_display",
            )
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )

    def occupied_display(self, obj):
        return obj.occupied
    occupied_display.short_description = "Occupied"

    def available_capacity_display(self, obj):
        return obj.available_capacity
    available_capacity_display.short_description = "Available"

    def is_full_display(self, obj):
        if obj.is_full:
            return format_html('<span style="color: red; font-weight: bold;">Full</span>')
        return format_html('<span style="color: green;">Available</span>')
    is_full_display.short_description = "Status"


# ==========================================================
#                           BIN
# ==========================================================
@admin.register(Bin)
class BinAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "shelf",
        "capacity",
        "occupied_display",
        "available_capacity_display",
        "is_full_display",
        "is_active",
        "created_at",
    )
    list_filter = (
        "is_active",
        "company",
        "shelf__rack__warehouse",
        "created_at",
    )
    search_fields = (
        "name",
        "code",
        "description",
        "shelf__name",
        "shelf__code",
        "shelf__rack__name",
        "shelf__rack__warehouse__name",
    )
    list_editable = ("is_active",)
    readonly_fields = (
        "code",
        "created_at",
        "updated_at",
        "occupied_display",
        "available_capacity_display",
        "is_full_display",
    )
    autocomplete_fields = ("company", "shelf")
    ordering = ("name",)

    fieldsets = (
        (None, {
            "fields": (
                "company",
                "shelf",
                "name",
                "code",
                "description",
                "photo",
                "capacity",
                "is_active",
            )
        }),
        ("Capacity Info", {
            "fields": (
                "occupied_display",
                "available_capacity_display",
                "is_full_display",
            )
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )

    def occupied_display(self, obj):
        return obj.occupied
    occupied_display.short_description = "Occupied"

    def available_capacity_display(self, obj):
        return obj.available_capacity
    available_capacity_display.short_description = "Available"

    def is_full_display(self, obj):
        if obj.is_full:
            return format_html('<span style="color: red; font-weight: bold;">Full</span>')
        return format_html('<span style="color: green;">Available</span>')
    is_full_display.short_description = "Status"