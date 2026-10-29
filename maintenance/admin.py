from django.contrib import admin
from .models import (
    MaintenanceTicket,
    MaintenanceTicketUpdate,
    MaintenanceTicketAttachment,
    TicketVisit,
    TicketSparePart,
)


class MaintenanceTicketUpdateInline(admin.TabularInline):
    model = MaintenanceTicketUpdate
    extra = 0
    readonly_fields = ("event_type", "status_at_event", "title", "remarks", "performed_by", "event_at", "created_at")
    can_delete = False


class MaintenanceTicketAttachmentInline(admin.TabularInline):
    model = MaintenanceTicketAttachment
    extra = 0
    readonly_fields = ("file", "title", "document_type", "uploaded_by", "created_at")


class TicketVisitInline(admin.TabularInline):
    model = TicketVisit
    extra = 0
    readonly_fields = ("visited_by", "visit_status", "planned_visit_date", "check_in_at", "check_out_at", "visit_location", "created_at")


class TicketSparePartInline(admin.TabularInline):
    model = TicketSparePart
    extra = 0


@admin.register(MaintenanceTicket)
class MaintenanceTicketAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_number",
        "maintenance_type",
        "company",
        "site_location",
        "asset_name",
        "priority",
        "status",
        "resolution_type",
        "assigned_engineer",
        "engineer_type",
        "reported_at",
        "completed_at",
    )
    list_filter = ("maintenance_type", "status", "priority", "engineer_type", "resolution_type", "reported_at")
    search_fields = (
        "ticket_number",
        "site_location",
        "asset_name",
        "asset_code",
        "batch_number",
        "serial_number",
        "company__name",
    )
    readonly_fields = ("ticket_number", "created_at", "updated_at")
    raw_id_fields = ("company", "component", "assigned_engineer", "reported_by")
    date_hierarchy = "reported_at"
    ordering = ("-reported_at", "-id")
    inlines = [
        MaintenanceTicketUpdateInline,
        TicketVisitInline,
        TicketSparePartInline,
        MaintenanceTicketAttachmentInline,
    ]


@admin.register(MaintenanceTicketUpdate)
class MaintenanceTicketUpdateAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "event_type", "status_at_event", "title", "performed_by", "event_at")
    list_filter = ("event_type", "event_at")
    search_fields = ("ticket__ticket_number", "title", "remarks")
    raw_id_fields = ("ticket", "performed_by")
    readonly_fields = ("created_at",)
    ordering = ("-event_at", "-id")


@admin.register(MaintenanceTicketAttachment)
class MaintenanceTicketAttachmentAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "title", "document_type", "uploaded_by", "created_at")
    list_filter = ("document_type", "created_at")
    search_fields = ("ticket__ticket_number", "title")
    raw_id_fields = ("ticket", "uploaded_by")
    readonly_fields = ("created_at",)


@admin.register(TicketVisit)
class TicketVisitAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ticket",
        "visited_by",
        "visit_status",
        "planned_visit_date",
        "check_in_at",
        "check_out_at",
        "visit_location",
    )
    list_filter = ("visit_status", "planned_visit_date")
    search_fields = ("ticket__ticket_number", "visit_location")
    raw_id_fields = ("ticket", "visited_by")
    readonly_fields = ("created_at", "updated_at")


@admin.register(TicketSparePart)
class TicketSparePartAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "part_name", "part_code", "component", "quantity", "from_warehouse", "created_at")
    search_fields = ("ticket__ticket_number", "part_name", "part_code")
    raw_id_fields = ("ticket", "component", "from_warehouse", "stock_movement")
    readonly_fields = ("created_at",)