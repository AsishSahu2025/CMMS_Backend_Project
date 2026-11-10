from django.contrib import admin
from .models import (
    MaintenanceNotification,
    MaintenanceTicket,
    MaintenanceTicketUpdate,
    MaintenanceTicketAttachment,
    ServiceProvider,
    TicketVisit,
    TicketSparePart,
)


class MaintenanceTicketUpdateInline(admin.TabularInline):
    model = MaintenanceTicketUpdate
    extra = 0
    readonly_fields = (
        "event_type",
        "status_at_event",
        "title",
        "remarks",
        "performed_by",
        "event_at",
        "created_at",
    )
    can_delete = False


class MaintenanceTicketAttachmentInline(admin.TabularInline):
    model = MaintenanceTicketAttachment
    extra = 0
    readonly_fields = (
        "file",
        "title",
        "document_type",
        "uploaded_by",
        "created_at",
    )


class TicketVisitInline(admin.TabularInline):
    model = TicketVisit
    extra = 0
    readonly_fields = (
        "visited_by",
        "visit_status",
        "planned_visit_date",
        "check_in_at",
        "check_out_at",
        "visit_location",
        "created_at",
    )


class TicketSparePartInline(admin.TabularInline):
    model = TicketSparePart
    extra = 0
    raw_id_fields = (
        "component",
        "raw_material",
        "from_warehouse",
        "stock_movement",
        "raw_material_stock_movement",
    )


@admin.register(MaintenanceTicket)
class MaintenanceTicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ticket_number",
        "maintenance_type",
        "company",
        "site_location",
        "component",
        "raw_material",
        "priority",
        "status",
        "resolution_type",
        "assigned_engineer",
        "engineer_type",
        "reported_at",
        "completed_at",
    )

    list_filter = (
        "maintenance_type",
        "status",
        "priority",
        "engineer_type",
        "resolution_type",
        "reported_at",
    )

    search_fields = (
        "ticket_number",
        "site_location",
        "batch_number",
        "serial_number",
        "company__company_name",
        "component__component_name",
        "component__component_code",
        "raw_material__name",
        "raw_material__code",
    )

    readonly_fields = (
        "ticket_number",
        "created_at",
        "updated_at",
    )

    raw_id_fields = (
        "company",
        "component",
        "raw_material",
        "assigned_engineer",
        "reported_by",
    )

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
    list_display = (
        "id",
        "ticket",
        "event_type",
        "status_at_event",
        "title",
        "performed_by",
        "performed_by_engineer",
        "event_at",
    )

    list_filter = ("event_type", "event_at")
    search_fields = (
        "ticket__ticket_number",
        "title",
        "remarks",
    )
    raw_id_fields = ("ticket", "performed_by")
    readonly_fields = ("created_at",)
    ordering = ("-event_at", "-id")


@admin.register(MaintenanceTicketAttachment)
class MaintenanceTicketAttachmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ticket",
        "title",
        "document_type",
        "uploaded_by",
        "uploaded_by_engineer",
        "file",
        "created_at",
    )

    list_filter = ("document_type", "created_at")
    search_fields = (
        "ticket__ticket_number",
        "title",
    )
    raw_id_fields = ("ticket", "uploaded_by")
    readonly_fields = ("created_at",)


@admin.register(TicketVisit)
class TicketVisitAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ticket",
        "visited_by",
        "visited_by_engineer",
        "visit_status",
        "planned_visit_date",
        "check_in_at",
        "check_out_at",
        "visit_location",
    )

    list_filter = ("visit_status", "planned_visit_date")
    search_fields = (
        "ticket__ticket_number",
        "visit_location",
    )
    raw_id_fields = ("ticket", "visited_by")
    readonly_fields = ("created_at", "updated_at")


@admin.register(TicketSparePart)
class TicketSparePartAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ticket",
        "part_name",
        "part_code",
        "component",
        "raw_material",
        "quantity",
        "from_warehouse",
        "stock_movement",
        "raw_material_stock_movement",
        "created_at",
    )

    search_fields = (
        "ticket__ticket_number",
        "part_name",
        "part_code",
        "component__component_name",
        "component__component_code",
        "raw_material__name",
        "raw_material__code",
    )

    raw_id_fields = (
        "ticket",
        "component",
        "raw_material",
        "from_warehouse",
        "stock_movement",
        "raw_material_stock_movement",
    )

    readonly_fields = ("created_at",)


@admin.register(ServiceProvider)
class ServiceProviderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "company",
        "name",
        "contact_person",
        "phone",
        "email",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "company",
        "created_at",
    )

    search_fields = (
        "name",
        "contact_person",
        "phone",
        "email",
        "company__company_name",
    )

    list_select_related = ("company",)

    ordering = ("-created_at",)

    readonly_fields = ("created_at",)

    list_per_page = 25


from django.contrib import admin
from .models import MaintenanceTestAttempt, MaintenanceTestChecklist


class MaintenanceTestChecklistInline(admin.TabularInline):
    model = MaintenanceTestChecklist
    extra = 1
    fields = ("item_name", "status", "remarks", "sort_order")
    ordering = ("sort_order",)


@admin.register(MaintenanceTestAttempt)
class MaintenanceTestAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ticket",
        "test_status",
        "performed_by",
        "performed_by_engineer",
        "created_at",
    )

    list_filter = (
        "test_status",
        "created_at",
    )

    search_fields = (
        "ticket__ticket_number",
        "test_procedure",
        "test_result",
        "performed_by__name",
        "performed_by_engineer__name",
    )

    readonly_fields = ("created_at",)

    inlines = [MaintenanceTestChecklistInline]

    ordering = ("-created_at", "-id")


@admin.register(MaintenanceTestChecklist)
class MaintenanceTestChecklistAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "test_attempt",
        "item_name",
        "status",
        "sort_order",
    )

    list_filter = (
        "status",
    )

    search_fields = (
        "item_name",
        "test_attempt__ticket__ticket_number",
    )

    ordering = ("sort_order", "id")

from django.contrib import admin
from .models import EngineerAssignmentHistory


@admin.register(EngineerAssignmentHistory)
class EngineerAssignmentHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "ticket",
        "engineer",
        "is_current",
        "assigned_at",
        "unassigned_at",
        "assigned_by",
        "reason_short",
    )

    list_filter = (
        "is_current",
        "assigned_at",
        "unassigned_at",
    )

    search_fields = (
        "ticket__ticket_number",
        "engineer__name",
        "engineer__email",
        "reason",
    )

    readonly_fields = (
        "assigned_at",
        "unassigned_at",
    )

    autocomplete_fields = (
        "ticket",
        "engineer",
        "assigned_by",
    )

    ordering = ("-assigned_at", "-id")

    list_select_related = (
        "ticket",
        "engineer",
        "assigned_by",
    )

    def reason_short(self, obj):
        if obj.reason:
            return obj.reason[:60] + "..." if len(obj.reason) > 60 else obj.reason
        return "-"

    reason_short.short_description = "Reason"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return True

@admin.register(MaintenanceNotification)
class MaintenanceNotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "ticket",
        "engineer",
        "event_type",
        "is_read",
        "created_at",
    )

    list_filter = (
        "event_type",
        "is_read",
        "created_at",
    )

    search_fields = (
        "title",
        "message",
        "ticket__ticket_number",
        "engineer__name",
        "engineer__email",
    )

    readonly_fields = (
        "company",
        "ticket",
        "engineer",
        "event_type",
        "title",
        "message",
        "details",
        "created_at",
    )

    ordering = ("-created_at",)

    list_per_page = 25

    def has_add_permission(self, request):
        return False