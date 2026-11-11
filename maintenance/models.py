from django.db import models
from django.utils import timezone
from django.conf import settings

from organizations.models import Company, Engineer

# ===============================================================
#                    MAINTENANCE TICKET 
# ===============================================================
class MaintenanceTicket(models.Model):

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    class Status(models.TextChoices):
        RAISED = "RAISED", "Raised"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        ASSIGNED = "ASSIGNED", "Assigned"
        REASSIGNED = "REASSIGNED", "Ticket Reassigned"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        UNRESOLVED = "UNRESOLVED", "Unresolved"
        RESOLVED = "RESOLVED", "Resolved"
        CANCELLED = "CANCELLED", "Cancelled"

    class ResolutionType(models.TextChoices):
        REPAIRED = "REPAIRED", "Repaired"
        REPLACED = "REPLACED", "Replaced"

    class EngineerType(models.TextChoices):
        IN_HOUSE = "IN_HOUSE", "In-House"
        THIRD_PARTY = "THIRD_PARTY", "Third-Party"

    class MaintenanceType(models.TextChoices):
        ONSITE = "ONSITE", "Onsite"
        OFFSITE = "OFFSITE", "Offsite"

    class IssueCategory(models.TextChoices):
        ELECTRICAL = "ELECTRICAL", "Electrical"
        MECHANICAL = "MECHANICAL", "Mechanical"
        HYDRAULIC = "HYDRAULIC", "Hydraulic"
        PNEUMATIC = "PNEUMATIC", "Pneumatic"
        INSTRUMENTATION = "INSTRUMENTATION", "Instrumentation"
        AUTOMATION = "AUTOMATION", "Automation"
        SOFTWARE = "SOFTWARE", "Software"
        STRUCTURAL = "STRUCTURAL", "Structural"
        PROCESS = "PROCESS", "Process"
        OTHER = "OTHER", "Other"

    company = models.ForeignKey("organizations.Company", on_delete=models.CASCADE, related_name="maintenance_tickets")
    ticket_number = models.CharField(max_length=30, unique=True, editable=False, blank=True)
    maintenance_type = models.CharField(max_length=20, choices=MaintenanceType.choices, default=MaintenanceType.ONSITE)
    site_location = models.CharField(max_length=255)
    component = models.ForeignKey("components.Component", on_delete=models.PROTECT, related_name="maintenance_tickets", null=True, blank=True)
    raw_material = models.ForeignKey("raw_materials.RawMaterial", on_delete=models.PROTECT, related_name="maintenance_tickets", null=True, blank=True)
    serial_number = models.CharField(max_length=100, blank=True, null=True)
    batch_number = models.CharField(max_length=100, blank=True, null=True)
    issue_category = models.CharField(max_length=100, choices=IssueCategory.choices, blank=True, null=True)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RAISED)
    resolution_type = models.CharField(max_length=20, choices=ResolutionType.choices, blank=True, null=True)
    sla_level = models.CharField(max_length=50, blank=True, null=True)
    description = models.TextField()
    work_performed = models.TextField(blank=True, null=True)
    remarks = models.TextField(blank=True, null=True)
    assigned_engineer = models.ForeignKey(Engineer, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_maintenance_tickets")
    service_provider = models.ForeignKey("ServiceProvider", on_delete=models.SET_NULL, null=True, blank=True, related_name="maintenance_tickets",)
    engineer_type = models.CharField(max_length=20, choices=EngineerType.choices, blank=True, null=True)
    planned_visit_date = models.DateField(blank=True, null=True)
    expected_resolution_date = models.DateField(blank=True, null=True)
    assignment_remarks = models.TextField(blank=True, null=True)
    contact_person = models.CharField(max_length=150, blank=True, null=True)
    contact_no = models.CharField(max_length=30, blank=True, null=True)
    contact_email = models.EmailField(blank=True, null=True)
    reported_by = models.ForeignKey( "organizations.Company", on_delete=models.PROTECT, related_name="reported_maintenance_tickets")
    reported_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "maintenance_tickets"
        ordering = ["-reported_at", "-id"]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["ticket_number"]),
            models.Index(fields=["maintenance_type"]),
            models.Index(fields=["status"]),
            models.Index(fields=["priority"]),
            models.Index(fields=["reported_at"]),
            models.Index(fields=["assigned_engineer"]),
            models.Index(fields=["service_provider"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        engineer_type="THIRD_PARTY",
                        service_provider__isnull=False,
                    )
                    | models.Q(engineer_type="IN_HOUSE")
                    | models.Q(engineer_type__isnull=True)
                    | models.Q(engineer_type="")
                ),
                name="third_party_requires_service_provider",
            ),
        ]

    def __str__(self):
        return self.ticket_number

    def _generate_ticket_number(self):
        last = MaintenanceTicket.objects.order_by("-id").first()
        n = 1
        if last and last.ticket_number:
            try:
                n = int(last.ticket_number.replace("MNT-", "")) + 1
            except (ValueError, TypeError):
                n = (last.id or 0) + 1
        return f"MNT-{n:04d}"

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            self.ticket_number = self._generate_ticket_number()
        super().save(*args, **kwargs)

    @property
    def current_assignment(self):
        return (
            self.assignment_history
            .filter(is_current=True)
            .select_related("engineer")
            .first()
        )

# ==============================================================
#                   MAINTENANCE TICKET UPDATE 
# ==============================================================
class MaintenanceTicketUpdate(models.Model):

    class EventType(models.TextChoices):
        TICKET_RAISED = "TICKET_RAISED", "Ticket Raised"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        ASSIGNED = "ASSIGNED", "Assigned to Engineer"
        STATUS_CHANGED = "STATUS_CHANGED", "Status Changed"
        ONSITE_VISIT = "ONSITE_VISIT", "Onsite Visit"
        SITE_CHECK_IN = "SITE_CHECK_IN", "Site Check-In"
        DIAGNOSIS_STARTED = "DIAGNOSIS_STARTED", "Diagnosis Started"
        REPAIR_IN_PROGRESS = "REPAIR_IN_PROGRESS", "Repair In Progress"
        REPLACE_IN_PROGRESS = "REPLACE_IN_PROGRESS", "Replace In Progress"
        WORK_IN_PROGRESS = "WORK_IN_PROGRESS", "Work In Progress"
        RESOLVED = "RESOLVED", "Resolved"
        CANCELLED = "CANCELLED", "Cancelled"
        REMARK = "REMARK", "Remark"
        TEST_PASSED = "TEST_PASSED", "Test Passed"
        TEST_FAILED = "TEST_FAILED", "Test Failed"
        REASSIGNED = "REASSIGNED", "Ticket Reassigned"

    ticket = models.ForeignKey(MaintenanceTicket, on_delete=models.CASCADE, related_name="updates")
    event_type = models.CharField(max_length=30, choices=EventType.choices)
    status_at_event = models.CharField(max_length=20, blank=True, null=True)
    title = models.CharField(max_length=255)
    remarks = models.TextField(blank=True, null=True)
    performed_by = models.ForeignKey(
        "organizations.Company",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_ticket_updates",
    )
    performed_by_engineer = models.ForeignKey(
        Engineer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_ticket_updates",
    )
    event_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "maintenance_ticket_updates"
        ordering = ["event_at", "id"]
        indexes = [
            models.Index(fields=["ticket", "event_at"]),
            models.Index(fields=["event_type"]),
        ]

    def __str__(self):
        return f"{self.ticket.ticket_number} - {self.event_type}"


class MaintenanceTicketAttachment(models.Model):

    class DocumentType(models.TextChoices):
        BEFORE = "BEFORE", "Before"
        DIAGNOSIS = "DIAGNOSIS", "Diagnosis"
        WORK = "WORK", "Work"
        TEST = "TEST", "Test"
        AFTER = "AFTER", "After"
        OTHER = "OTHER", "Other"

    ticket = models.ForeignKey(MaintenanceTicket, on_delete=models.CASCADE, related_name="attachments")
    ticket_update = models.ForeignKey("MaintenanceTicketUpdate", on_delete=models.SET_NULL, null=True,blank=True, related_name="attachments")
    file = models.FileField(upload_to="maintenance_tickets/%Y/%m/")
    title = models.CharField(max_length=255, blank=True, null=True)
    document_type = models.CharField(max_length=20, choices=DocumentType.choices, default=DocumentType.OTHER)
    uploaded_by = models.ForeignKey("organizations.Company", on_delete=models.PROTECT, related_name="maintenance_ticket_attachments")
    uploaded_by_engineer = models.ForeignKey(
        Engineer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_ticket_attachments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "maintenance_ticket_attachments"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title or f"Attachment-{self.id}"


class TicketVisit(models.Model):

    class VisitStatus(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        CHECKED_IN = "CHECKED_IN", "Checked In"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    ticket = models.ForeignKey(MaintenanceTicket, on_delete=models.CASCADE, related_name="visits")
    visited_by = models.ForeignKey("organizations.Company", on_delete=models.PROTECT, related_name="maintenance_ticket_visits")
    visited_by_engineer = models.ForeignKey(
        Engineer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_ticket_visits",
    )
    visit_status = models.CharField(max_length=20, choices=VisitStatus.choices, default=VisitStatus.SCHEDULED)
    planned_visit_date = models.DateField(blank=True, null=True)
    check_in_at = models.DateTimeField(blank=True, null=True)
    check_out_at = models.DateTimeField(blank=True, null=True)
    visit_location = models.CharField(max_length=255, blank=True, null=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, blank=True, null=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, blank=True, null=True)
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "maintenance_ticket_visits"
        ordering = ["-check_in_at", "-id"]

    def __str__(self):
        return f"{self.ticket.ticket_number} - visit"

    @property
    def duration_display(self):
        if self.check_in_at and self.check_out_at:
            seconds = int((self.check_out_at - self.check_in_at).total_seconds())
            hours, rem = divmod(max(seconds, 0), 3600)
            minutes = rem // 60
            return f"{hours} H {minutes} MIN"
        return None


class TicketSparePart(models.Model):

    ticket = models.ForeignKey(MaintenanceTicket, on_delete=models.CASCADE, related_name="spare_parts")
    component = models.ForeignKey("components.Component", on_delete=models.PROTECT, related_name="ticket_spare_parts", null=True, blank=True)
    component_serials = models.ManyToManyField("components.ComponentSerial", blank=True, related_name="ticket_spare_parts")
    raw_material = models.ForeignKey("raw_materials.RawMaterial", on_delete=models.PROTECT, related_name="ticket_spare_parts", null=True, blank=True)
    raw_materials_units = models.ManyToManyField("raw_materials.RawMaterialUnit", blank=True, related_name="ticket_spare_parts")
    part_name = models.CharField(max_length=255, blank=True, null=True)
    part_code = models.CharField(max_length=100, blank=True, null=True)
    quantity = models.PositiveIntegerField(default=1)
    from_warehouse = models.ForeignKey("warehouses.Warehouse", on_delete=models.SET_NULL, null=True, blank=False, related_name="ticket_spare_parts")
    stock_movement = models.ForeignKey("components.ComponentStockMovement", on_delete=models.SET_NULL, null=True, blank=True, related_name="ticket_spare_parts")
    raw_material_stock_movement = models.ForeignKey("raw_materials.RawMaterialStockMovement", on_delete=models.SET_NULL, null=True, blank=True, related_name="ticket_spare_parts")
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "maintenance_ticket_spare_parts"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(component__isnull=False, raw_material__isnull=True)
                    | models.Q(component__isnull=True, raw_material__isnull=False)
                ),
                name="ticket_spare_part_exactly_one_asset",
            ),
        ]

    def __str__(self):
        return f"{self.ticket.ticket_number} - {self.part_name or self.component_id or self.raw_material_id}"


class ServiceProvider(models.Model):
    company = models.ForeignKey("organizations.Company", on_delete=models.CASCADE, related_name="service_providers")
    name = models.CharField(max_length=255)
    contact_person = models.CharField(max_length=150, blank=True, null=True)
    phone = models.CharField(max_length=30, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "service_providers"

    def __str__(self):
        return self.name


class MaintenanceTestAttempt(models.Model):

    class TestStatus(models.TextChoices):
        PASS = "PASS", "Passed"
        FAIL = "FAIL", "Failed"

    ticket = models.ForeignKey(MaintenanceTicket, on_delete=models.CASCADE,related_name="test_attempts",)
    test_status = models.CharField(max_length=10, choices=TestStatus.choices)
    remarks = models.TextField(blank=True, null=True)
    performed_by = models.ForeignKey(
        "organizations.Company",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_test_attempts",
    )
    performed_by_engineer = models.ForeignKey(
        Engineer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_test_attempts",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "maintenance_test_attempts"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["ticket", "created_at"]),
            models.Index(fields=["test_status"]),
        ]

    def __str__(self):
        return f"{self.ticket.ticket_number} - {self.test_status}"


class MaintenanceTestChecklist(models.Model):

    class ChecklistStatus(models.TextChoices):
        OK = "OK", "OK"
        DONE = "DONE", "Done"
        FAILED = "FAILED", "Failed"
        NOT_REQUIRED = "NOT_REQUIRED", "Not_Required"

    test_attempt = models.ForeignKey(MaintenanceTestAttempt, on_delete=models.CASCADE, related_name="checklist_items",)
    item_name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=ChecklistStatus.choices, default=ChecklistStatus.OK,)
    remarks = models.TextField(blank=True, null=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "maintenance_test_checklists"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.item_name} - {self.status}"

class EngineerAssignmentHistory(models.Model):
    ticket = models.ForeignKey(MaintenanceTicket, on_delete=models.CASCADE, related_name="assignment_history",)
    engineer = models.ForeignKey(Engineer, on_delete=models.PROTECT, related_name="ticket_assignment_history",)
    assigned_by = models.ForeignKey("organizations.Company", on_delete=models.SET_NULL, null=True, blank=True, related_name="engineer_assignments_made",)
    assigned_at = models.DateTimeField(auto_now_add=True)
    unassigned_at = models.DateTimeField(null=True, blank=True)
    reason = models.TextField(blank=True, null=True)
    is_current = models.BooleanField(default=True)
    class Meta:
        db_table = "maintenance_engineer_assignment_history"
        ordering = ["-assigned_at", "-id"]
        indexes = [
            models.Index(fields=["ticket", "is_current"]),
            models.Index(fields=["engineer", "assigned_at"]),
        ]

    def __str__(self):
        status = "Current" if self.is_current else "Previous"
        return f"{self.ticket.ticket_number} → {self.engineer} ({status})"

class MaintenanceNotification(models.Model):

    class EventType(models.TextChoices):
        SITE_CHECK_IN = "SITE_CHECK_IN", "Site Check In"
        SITE_CHECK_OUT = "SITE_CHECK_OUT", "Site Check Out"
        DIAGNOSIS_STARTED = "DIAGNOSIS_STARTED", "Diagnosis Started"
        REPAIR_IN_PROGRESS = "REPAIR_IN_PROGRESS", "Repair In Progress"
        REPLACE_IN_PROGRESS = "REPLACE_IN_PROGRESS", "Replacement In Progress"
        TEST_PASSED = "TEST_PASSED", "Test Passed"
        TEST_FAILED = "TEST_FAILED", "Test Failed"
        RESOLVED = "RESOLVED", "Ticket Resolved"
        ASSIGNED = "ASSIGNED", "Ticket Assigned"
        REASSIGNED = "REASSIGNED", "Engineer Reassigned"

    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="maintenance_notifications")
    ticket = models.ForeignKey(MaintenanceTicket,on_delete=models.CASCADE,related_name="notifications")
    engineer = models.ForeignKey(Engineer,on_delete=models.SET_NULL,null=True,blank=True)
    event_type = models.CharField(max_length=30,choices=EventType.choices)
    title = models.CharField(max_length=150)
    message = models.CharField(max_length=255)
    details = models.JSONField(default=dict, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]