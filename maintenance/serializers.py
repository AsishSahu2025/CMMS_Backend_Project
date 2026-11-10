from django.db.models import Prefetch
from rest_framework import serializers
from django.contrib.auth import get_user_model, models
from components.models import ComponentSerial
from documents import tests
from raw_materials.models import RawMaterialUnit
from organizations.models import Company, Engineer

from .models import (
    EngineerAssignmentHistory,
    MaintenanceTestAttempt,
    MaintenanceTestChecklist,
    MaintenanceTicket,
    MaintenanceTicketUpdate,
    MaintenanceTicketAttachment,
    TicketVisit,
    TicketSparePart,
    ServiceProvider,
    MaintenanceNotification
)

User = get_user_model()


# =========================================================
# Service Provider
# =========================================================
class ServiceProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceProvider
        fields = [
            "id",
            "name",
            "contact_person",
            "phone",
            "email",
            "address",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ServiceProviderCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceProvider
        fields = [
            "name",
            "contact_person",
            "phone",
            "email",
            "address",
            "is_active",
        ]
        extra_kwargs = {
            "name": {"required": True},
            "contact_person": {"required": False, "allow_null": True},
            "phone": {"required": False, "allow_null": True},
            "email": {"required": False, "allow_null": True},
            "address": {"required": False, "allow_null": True},
            "is_active": {"required": False},
        }


# =========================================================
# Spare Parts
# =========================================================


class TicketSparePartSerializer(serializers.ModelSerializer):
    component_name = serializers.CharField(
        source="component.component_name",
        read_only=True,
        default=None,
    )
    component_code = serializers.CharField(
        source="component.component_code",
        read_only=True,
        default=None,
    )
    raw_material_name = serializers.CharField(
        source="raw_material.name",
        read_only=True,
        default=None,
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code",
        read_only=True,
        default=None,
    )
    warehouse_name = serializers.CharField(
        source="from_warehouse.name",
        read_only=True,
        default=None,
    )

    component_serials = serializers.SerializerMethodField()
    raw_material_units = serializers.SerializerMethodField()

    class Meta:
        model = TicketSparePart
        fields = [
            "id",
            "ticket",
            "component",
            "component_name",
            "component_code",
            "component_serials",
            "raw_material",
            "raw_material_name",
            "raw_material_code",
            "raw_material_units",
            "quantity",
            "from_warehouse",
            "warehouse_name",
            "stock_movement",
            "raw_material_stock_movement",
            "remarks",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "ticket",
            "stock_movement",
            "raw_material_stock_movement",
            "component_serials",
            "raw_material_units",
            "created_at",
        ]
        extra_kwargs = {
            "from_warehouse": {
                "required": True,
                "allow_null": False,
            },
            "quantity": {
                "required": True,
                "min_value": 1,
            },
        }

    def get_component_serials(self, obj):
        if not obj.component_id:
            return None

        return [
            {
                "id": serial.id,
                "serial_number": serial.serial_number,
                "status": serial.status,
                "batch_number": serial.batch_number,
            }
            for serial in obj.component_serials.all()
        ]

    def get_raw_material_units(self, obj):
        if not obj.raw_material_id:
            return None

        return [
            {
                "id": unit.id,
                "unit_code": unit.unit_code,
                "quantity": str(unit.quantity),
                "quantity_unit": unit.quantity_unit,
                "unit_cost": str(unit.unit_cost),
                "status": unit.status,
            }
            for unit in obj.raw_materials_units.all()
        ]

    def validate(self, attrs):
        component = attrs.get(
            "component",
            getattr(self.instance, "component", None),
        )

        raw_material = attrs.get(
            "raw_material",
            getattr(self.instance, "raw_material", None),
        )

        from_warehouse = attrs.get(
            "from_warehouse",
            getattr(self.instance, "from_warehouse", None),
        )

        if component is not None and raw_material is not None:
            raise serializers.ValidationError(
                {
                    "asset": (
                        "Select either a component or a raw material, "
                        "not both."
                    )
                }
            )

        if component is None and raw_material is None:
            raise serializers.ValidationError(
                {
                    "asset": "Select either a component or a raw material."
                }
            )

        if from_warehouse is None:
            raise serializers.ValidationError(
                {
                    "from_warehouse": "Warehouse is mandatory."
                }
            )

        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)

        if instance.component_id:
            data.pop("raw_material", None)
            data.pop("raw_material_name", None)
            data.pop("raw_material_code", None)
            data.pop("raw_material_units", None)
            data.pop("raw_material_stock_movement", None)

        elif instance.raw_material_id:
            data.pop("component", None)
            data.pop("component_name", None)
            data.pop("component_code", None)
            data.pop("component_serials", None)
            data.pop("stock_movement", None)

        return data

    
# =========================================================
# Ticket List
# =========================================================

class MaintenanceTicketListSerializer(serializers.ModelSerializer):
    assigned_engineer_name = serializers.SerializerMethodField()
    asset_image = serializers.SerializerMethodField()

    spare_parts = TicketSparePartSerializer(
        many=True,
        read_only=True,
    )

    ticket_raised_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    under_review_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    engineer_assigned_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    engineer_type_display = serializers.CharField(
        source="get_engineer_type_display",
        read_only=True,
        default=None,
    )
    site_check_in_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    site_check_out_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    diagnosis_started_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    repair_in_progress_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    replace_in_progress_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    work_in_progress_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    resolved_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )
    cancelled_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    priority_display = serializers.CharField(
        source="get_priority_display",
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    maintenance_type_display = serializers.CharField(
        source="get_maintenance_type_display",
        read_only=True,
    )

    component_name = serializers.CharField(
        source="component.component_name",
        read_only=True,
        default=None,
    )

    component_code = serializers.CharField(
        source="component.component_code",
        read_only=True,
        default=None,
    )

    raw_material_name = serializers.CharField(
        source="raw_material.name",
        read_only=True,
        default=None,
    )

    raw_material_code = serializers.CharField(
        source="raw_material.code",
        read_only=True,
        default=None,
    )

    service_provider_name = serializers.CharField(
        source="service_provider.name",
        read_only=True,
        default=None,
    )

    class Meta:
        model = MaintenanceTicket
        fields = [
            "id",
            "ticket_number",
            "maintenance_type",
            "maintenance_type_display",
            "site_location",

            "component",
            "component_name",
            "component_code",

            "raw_material",
            "raw_material_name",
            "raw_material_code",
            "batch_number",

            "asset_image",         

            "priority",
            "priority_display",
            "status",
            "status_display",

            "assigned_engineer",
            "assigned_engineer_name",
            "engineer_type",
            "engineer_type_display",
            "service_provider",
            "service_provider_name",

            "ticket_raised_at",
            "under_review_at",
            "engineer_assigned_at",
            "site_check_in_at",
            "site_check_out_at",
            "diagnosis_started_at",
            "repair_in_progress_at",
            "replace_in_progress_at",
            "work_in_progress_at",
            "resolved_at",
            "cancelled_at",

            "planned_visit_date",
            "expected_resolution_date",
            "completed_at",

            "spare_parts",
        ]

    def get_asset_image(self, obj):
        request = self.context.get("request")

        def build_absolute_url(file_field):
            if not file_field:
                return None
            url = file_field.url
            if request:
                return request.build_absolute_uri(url)
            return url

        # Component image
        if obj.component_id:
            image_doc = (
                obj.component.documents
                .filter(document_type="IMAGE", is_active=True)
                .order_by("-created_at")
                .first()
            )
            if image_doc and image_doc.document:
                return build_absolute_url(image_doc.document)

        # Raw Material image
        if obj.raw_material_id and obj.raw_material.photo:
            return build_absolute_url(obj.raw_material.photo)

        return None

    def to_representation(self, instance):
        data = super().to_representation(instance)

        if not data.get("ticket_raised_at") and instance.reported_at:
            data["ticket_raised_at"] = instance.reported_at.isoformat()

        if instance.component_id:
            data.pop("raw_material", None)
            data.pop("raw_material_name", None)
            data.pop("raw_material_code", None)

        elif instance.raw_material_id:
            data.pop("component", None)
            data.pop("component_name", None)
            data.pop("component_code", None)

        tests = MaintenanceTestAttemptSerializer(
            instance.test_attempts.all(),
            many=True,
            context=self.context,
        ).data

        return data

    def get_assigned_engineer_name(self, obj):
        if not obj.assigned_engineer:
            return None

        return (
            getattr(obj.assigned_engineer, "name", None)
            or str(obj.assigned_engineer)
        )

# =========================================================
# Ticket Create
# =========================================================
class MaintenanceTicketCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = MaintenanceTicket
        fields = [
            "maintenance_type",
            "site_location",
            "component",
            "raw_material",
            "serial_number",
            "batch_number",
            "issue_category",
            "priority",
            "description",
            "sla_level",
            "contact_person",
            "contact_no",
            "contact_email",
        ]
        extra_kwargs = {
            "site_location": {"required": True},
            "description": {"required": True},
            "priority": {"required": False},
            "maintenance_type": {"required": False},
            "component": {"required": False, "allow_null": True},
            "raw_material": {"required": False, "allow_null": True},
            "serial_number": {
                "required": False,
                "allow_null": True,
                "allow_blank": True,
            },
            "batch_number": {
                "required": False,
                "allow_null": True,
                "allow_blank": True,
            },
            "issue_category": {"required": False, "allow_null": True},
            "sla_level": {"required": False, "allow_null": True},
            "contact_person": {"required": False, "allow_null": True},
            "contact_no": {"required": False, "allow_null": True},
            "contact_email": {"required": False, "allow_null": True},
        }

    def validate(self, attrs):
        component = attrs.get("component")
        raw_material = attrs.get("raw_material")
        serial_number = (attrs.get("serial_number") or "").strip() or None
        attrs["serial_number"] = serial_number

        if component and raw_material:
            raise serializers.ValidationError(
                {"component": "Select either a component or a raw material, not both."}
            )

        if not component and not raw_material:
            raise serializers.ValidationError(
                {"component": "Either component or raw material is required."}
            )

        company = self.context["request"].user

        if component:
            if component.company_id != company.id:
                raise serializers.ValidationError(
                    {"component": "Selected component does not belong to your company."}
                )

            if serial_number:
                component_serial = ComponentSerial.objects.filter(
                    company=company,
                    component=component,
                    serial_number=serial_number,
                    is_active=True,
                ).first()

                if not component_serial:
                    raise serializers.ValidationError(
                        {
                            "serial_number": (
                                "Serial does not exist for this component. "
                                "Use unit serial (e.g. AUTO-0001-000001), not component_code."
                            )
                        }
                    )

                if component_serial.status != ComponentSerial.Status.ISSUED:
                    raise serializers.ValidationError(
                        {
                            "serial_number": (
                                f"Serial must be ISSUED (in field). "
                                f"Current status: {component_serial.status}."
                            )
                        }
                    )

                attrs["serial_number"] = component_serial.serial_number
                attrs["batch_number"] = (
                    attrs.get("batch_number") or component_serial.batch_number
                )
            else:
                component_serial = (
                    ComponentSerial.objects.filter(
                        company=company,
                        component=component,
                        status=ComponentSerial.Status.ISSUED,
                        is_active=True,
                    )
                    .order_by("created_at", "id")
                    .first()
                )

                if not component_serial:
                    raise serializers.ValidationError(
                        {
                            "component": (
                                "No ISSUED serial found for this component. "
                                "Issue stock (goods issue) first, or pass serial_number."
                            )
                        }
                    )

                attrs["serial_number"] = component_serial.serial_number
                attrs["batch_number"] = component_serial.batch_number

        if raw_material:
            if raw_material.company_id != company.id:
                raise serializers.ValidationError(
                    {
                        "raw_material": "Selected raw material does not belong to your company."
                    }
                )

            if serial_number:
                raw_unit = (
                    RawMaterialUnit.objects.filter(
                        raw_material=raw_material,
                        raw_material__company=company,
                        unit_code=serial_number,
                    )
                    .select_related("receipt")
                    .first()
                )

                if not raw_unit:
                    raise serializers.ValidationError(
                        {
                            "serial_number": (
                                "Unit code does not exist for this raw material."
                            )
                        }
                    )

                attrs["serial_number"] = raw_unit.unit_code
                attrs["batch_number"] = attrs.get("batch_number") or (
                    raw_unit.receipt.batch_number if raw_unit.receipt_id else None
                )
            else:
                raw_unit = (
                    RawMaterialUnit.objects.filter(
                        raw_material=raw_material,
                        raw_material__company=company,
                        status=RawMaterialUnit.Status.AVAILABLE,
                    )
                    .select_related("receipt")
                    .order_by("created_at", "id")
                    .first()
                )

                if not raw_unit:
                    raise serializers.ValidationError(
                        {
                            "raw_material": "No available unit found for this raw material."
                        }
                    )

                attrs["serial_number"] = raw_unit.unit_code
                attrs["batch_number"] = (
                    raw_unit.receipt.batch_number if raw_unit.receipt_id else None
                )

        return attrs


# =========================================================
# Ticket Detail / Update
# =========================================================
class MaintenanceTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceTicket
        fields = [
            "id",
            "ticket_number",
            "maintenance_type",
            "site_location",
            "component",
            "raw_material",
            "serial_number",
            "batch_number",
            "issue_category",
            "priority",
            "status",
            "resolution_type",
            "sla_level",
            "description",
            "work_performed",
            "remarks",
            "assigned_engineer",
            "service_provider",
            "planned_visit_date",
            "expected_resolution_date",
            "assignment_remarks",
            "contact_person",
            "contact_no",
            "contact_email",
            "reported_by",
            "completed_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "ticket_number",
            "reported_by",
            "status",
            "planned_visit_date",
            "expected_resolution_date",
            "assignment_remarks",
            "resolution_type",
            "work_performed",
            "completed_at",
            "created_at",
            "updated_at",
        ]

    def _event_dates(self, obj):
        if not hasattr(obj, "_cached_event_dates"):
            event_map = {
                "TICKET_RAISED": "ticket_raised_at",
                "UNDER_REVIEW": "under_review_at",
                "ASSIGNED": "engineer_assigned_at",
                "REASSIGNED": "reassigned_at",
                "SITE_CHECK_IN": "site_check_in_at",
                "ONSITE_VISIT": "site_check_out_at",
                "DIAGNOSIS_STARTED": "diagnosis_started_at",
                "REPAIR_IN_PROGRESS": "repair_in_progress_at",
                "REPLACE_IN_PROGRESS": "replace_in_progress_at",
                "WORK_IN_PROGRESS": "work_in_progress_at",
                "RESOLVED": "resolved_at",
                "CANCELLED": "cancelled_at",
            }

            dates = {v: None for v in event_map.values()}

            for upd in obj.updates.all().order_by("event_at", "id"):
                key = event_map.get(upd.event_type)

                if key and dates[key] is None:
                    dates[key] = upd.event_at

            if dates["ticket_raised_at"] is None:
                dates["ticket_raised_at"] = obj.reported_at

            obj._cached_event_dates = dates

        return obj._cached_event_dates

    def _get_attachment_url(self, attachment):
        request = self.context.get("request")

        if not attachment.file:
            return None

        file_url = attachment.file.url

        if request:
            return request.build_absolute_uri(file_url)

        return file_url

    def _build_timeline(self, obj, attachments=None):
        result = []
        status_labels = dict(MaintenanceTicket.Status.choices)

        if attachments is None:
            attachments = list(
                obj.attachments.select_related(
                    "uploaded_by",
                    "uploaded_by_engineer",
                    "ticket_update",
                ).all()
            )

        updates = obj.updates.all().order_by("event_at", "id")

        for upd in updates:
            company = upd.performed_by
            engineer = upd.performed_by_engineer

            company_data = None
            engineer_data = None

            if company:
                company_name = (
                    getattr(company, "company_name", None)
                    or getattr(company, "name", None)
                    or getattr(company, "email", None)
                    or str(company)
                )

                company_data = {
                    "id": company.id,
                    "name": company_name,
                }

            if engineer:
                engineer_data = {
                    "id": engineer.id,
                    "name": engineer.name,
                }

            if engineer_data:
                performed_by = {
                    "id": engineer.id,
                    "name": engineer.name,
                    "type": "ENGINEER",
                }

            elif company_data:
                performed_by = {
                    "id": company.id,
                    "name": company_data["name"],
                    "type": "COMPANY",
                }

            else:
                performed_by = None

            event_images = []

            for attachment in attachments:
                if attachment.ticket_update_id != upd.id:
                    continue

                uploaded_by_name = None

                if attachment.uploaded_by:
                    uploader = attachment.uploaded_by

                    uploaded_by_name = (
                        getattr(uploader, "company_name", None)
                        or getattr(uploader, "name", None)
                        or getattr(uploader, "email", None)
                        or str(uploader)
                    )

                event_images.append({
                    "id": attachment.id,
                    "title": attachment.title,
                    "document_type": attachment.document_type,
                    "document_type_display": (
                        attachment.get_document_type_display()
                    ),
                    "file_url": self._get_attachment_url(attachment),
                    "uploaded_by": attachment.uploaded_by_id,
                    "uploaded_by_name": uploaded_by_name,
                    "uploaded_by_engineer": (
                        attachment.uploaded_by_engineer_id
                    ),
                    "uploaded_by_engineer_name": (
                        attachment.uploaded_by_engineer.name
                        if attachment.uploaded_by_engineer
                        else None
                    ),
                    "created_at": attachment.created_at,
                })

            event_status = (
                "REASSIGNED"
                if upd.event_type == MaintenanceTicketUpdate.EventType.REASSIGNED
                else upd.status_at_event
            )

            event_status_label = (
                "Reassigned"
                if upd.event_type == MaintenanceTicketUpdate.EventType.REASSIGNED
                else status_labels.get(upd.status_at_event)
                if upd.status_at_event
                else None
            )

            result.append({
                "event_type": upd.event_type,
                "label": upd.get_event_type_display(),
                "at": upd.event_at,
                "status": event_status,
                "status_label": event_status_label,
                "title": upd.title,
                "remarks": upd.remarks,
                "by": performed_by,
                "company": company_data,
                "engineer": engineer_data,
                "images": event_images,
            })

        return result

    def get_assigned_engineer_details(self, obj):
        eng = obj.assigned_engineer

        if not eng:
            return None

        return {
            "id": eng.id,
            "name": getattr(eng, "name", None),
            "email": getattr(eng, "email", None),
            "phone": getattr(eng, "phone", None) or getattr(eng, "mobile", None),
            "engineer_type": getattr(eng, "engineer_type", None),
            "engineer_type_display": (
                eng.get_engineer_type_display()
                if hasattr(eng, "get_engineer_type_display")
                else None
            ),
            "is_current": True,
        }

    def get_service_provider_details(self, obj):
        sp = obj.service_provider

        if not sp:
            return None

        return {
            "id": sp.id,
            "name": getattr(sp, "name", None),
            "contact_person": getattr(sp, "contact_person", None),
            "phone": getattr(sp, "phone", None),
            "email": getattr(sp, "email", None),
            "address": getattr(sp, "address", None),
            "is_active": getattr(sp, "is_active", None),
        }

    def get_reported_by_name(self, obj):
        if not obj.reported_by:
            return None

        user = obj.reported_by
        full_name = ""

        if hasattr(user, "get_full_name"):
            full_name = (user.get_full_name() or "").strip()

        if full_name:
            return full_name

        first = getattr(user, "first_name", "") or ""
        last = getattr(user, "last_name", "") or ""

        name = f"{first} {last}".strip()

        if name:
            return name

        if getattr(user, "name", None):
            return user.name

        return getattr(user, "email", str(user))

    def to_representation(self, instance):
        request = self.context.get("request")

        def build_absolute_url(file_field):
            if not file_field:
                return None

            url = file_field.url

            if request:
                return request.build_absolute_uri(url)

            return url

        if instance.component_id:
            image_doc = (
                instance.component.documents
                .filter(document_type="IMAGE", is_active=True)
                .order_by("-created_at")
                .first()
            )

            asset_image = (
                build_absolute_url(image_doc.document)
                if image_doc else None
            )

            asset = {
                "type": "component",
                "id": instance.component_id,
                "name": instance.component.component_name,
                "code": instance.component.component_code,
                "serial_number": instance.serial_number,
                "batch_number": instance.batch_number,
                "image": asset_image,
            }

        elif instance.raw_material_id:
            asset_image = build_absolute_url(instance.raw_material.photo)

            asset = {
                "type": "raw_material",
                "id": instance.raw_material_id,
                "name": instance.raw_material.name,
                "code": instance.raw_material.code,
                "serial_number": instance.serial_number,
                "batch_number": instance.batch_number,
                "image": asset_image,
            }

        else:
            asset = None

        # ---------- Visits ----------
        visits_qs = getattr(instance, "prefetched_visits", None)

        if visits_qs is None:
            visits_qs = instance.visits.all()

        # ---------- Attachments ----------
        attachments_qs = getattr(instance, "prefetched_attachments", None)

        if attachments_qs is None:
            attachments_qs = instance.attachments.all()

        attachments = list(attachments_qs)

        # ---------- Spare Parts ----------
        spare_parts_qs = getattr(instance, "prefetched_spare_parts", None)

        if spare_parts_qs is None:
            spare_parts_qs = (
                instance.spare_parts.select_related(
                    "component",
                    "raw_material",
                    "from_warehouse",
                    "stock_movement",
                    "raw_material_stock_movement",
                )
                .prefetch_related(
                    "component_serials",
                    "raw_materials_units",
                )
            )

        # ---------- Test Attempts ----------
        test_attempts_data = MaintenanceTestAttemptSerializer(
            instance.test_attempts.all(),
            many=True,
            context=self.context,
        ).data

        # ---------- Assignment History ----------
        assignment_history = EngineerAssignmentHistorySerializer(
            instance.assignment_history.filter(
                is_current=False
            ).select_related(
                "engineer",
                "assigned_by",
            ).order_by("-assigned_at", "-id"),
            many=True,
            context=self.context,
        ).data

        return {
            "id": instance.id,
            "ticket_number": instance.ticket_number,
            "status": instance.status,
            "status_display": instance.get_status_display(),
            "priority": instance.priority,
            "priority_display": instance.get_priority_display(),
            "maintenance_type": instance.maintenance_type,
            "maintenance_type_display": instance.get_maintenance_type_display(),
            "resolution_type": instance.resolution_type,
            "resolution_type_display": (
                instance.get_resolution_type_display()
                if instance.resolution_type
                else None
            ),
            "asset": asset,
            "location": {
                "site_location": instance.site_location,
            },
            "assignment": {
                "engineer": self.get_assigned_engineer_details(instance),
                "service_provider": self.get_service_provider_details(instance),
                "planned_visit_date": instance.planned_visit_date,
                "expected_resolution_date": instance.expected_resolution_date,
                "assignment_remarks": instance.assignment_remarks,
            },
            "assignment_history": assignment_history,          
            "dates": self._event_dates(instance),
            "timeline": self._build_timeline(instance, attachments),
            "visits": TicketVisitSerializer(
                visits_qs,
                many=True,
            ).data,
            "tests": test_attempts_data,
            "spare_parts": TicketSparePartSerializer(
                spare_parts_qs,
                many=True,
            ).data,
            "description": instance.description,
            "work_performed": instance.work_performed,
            "remarks": instance.remarks,
            "issue_category": instance.issue_category,
            "sla_level": instance.sla_level,
            "contact": {
                "person": instance.contact_person,
                "phone": instance.contact_no,
                "email": instance.contact_email,
            },
            "reported_by": {
                "id": instance.reported_by_id,
                "name": self.get_reported_by_name(instance),
            },
            "completed_at": instance.completed_at,
            "created_at": instance.created_at,
            "updated_at": instance.updated_at,
        }

    def validate(self, attrs):
        component = attrs.get(
            "component",
            self.instance.component if self.instance else None,
        )

        raw_material = attrs.get(
            "raw_material",
            self.instance.raw_material if self.instance else None,
        )

        if component is not None and raw_material is not None:
            raise serializers.ValidationError(
                {
                    "component": (
                        "Select either a component or a raw material, not both."
                    )
                }
            )

        if component is None and raw_material is None:
            raise serializers.ValidationError(
                {"component": ("Either component or raw material is required.")}
            )

        return attrs


# =========================================================
# Timeline / Updates
# =========================================================
class MaintenanceTicketUpdateSerializer(serializers.ModelSerializer):
    event_type_display = serializers.CharField(
        source="get_event_type_display", read_only=True
    )
    performed_by_name = serializers.SerializerMethodField()
    performed_by_engineer_name = serializers.SerializerMethodField()
    ticket_number = serializers.CharField(source="ticket.ticket_number", read_only=True)
    ticket_status = serializers.CharField(source="ticket.status", read_only=True)
    status_at_event_display = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceTicketUpdate
        fields = [
            "id",
            "ticket",
            "ticket_number",
            "ticket_status",
            "event_type",
            "event_type_display",
            "status_at_event",
            "status_at_event_display",
            "title",
            "remarks",
            "performed_by",
            "performed_by_name",
            "performed_by_engineer",
            "performed_by_engineer_name",
            "event_at",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_performed_by_name(self, obj):
        if not obj.performed_by:
            return None

        company = obj.performed_by
        return (
            getattr(company, "company_name", None)
            or getattr(company, "name", None)
            or getattr(company, "email", None)
            or str(company)
        )

    def get_performed_by_engineer_name(self, obj):
        if not obj.performed_by_engineer:
            return None

        return obj.performed_by_engineer.name

    def get_status_at_event_display(self, obj):
        if not obj.status_at_event:
            return None

        labels = dict(MaintenanceTicket.Status.choices)
        return labels.get(obj.status_at_event, obj.status_at_event)


# =========================================================
# Attachments
# =========================================================
class MaintenanceTicketAttachmentSerializer(serializers.ModelSerializer):
    document_type_display = serializers.CharField(
        source="get_document_type_display", read_only=True
    )
    file_url = serializers.SerializerMethodField()
    uploaded_by_name = serializers.SerializerMethodField()
    uploaded_by_engineer_name = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceTicketAttachment
        fields = [
            "id",
            "ticket",
            "file",
            "file_url",
            "title",
            "document_type",
            "document_type_display",
            "uploaded_by",
            "uploaded_by_name",
            "uploaded_by_engineer",
            "uploaded_by_engineer_name",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "uploaded_by",
            "uploaded_by_engineer",
            "created_at",
        ]

    def get_file_url(self, obj):
        request = self.context.get("request")

        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)

        if obj.file:
            return obj.file.url

        return None

    def get_uploaded_by_name(self, obj):
        if not obj.uploaded_by:
            return None

        user = obj.uploaded_by
        return getattr(user, "name", None) or getattr(user, "email", None) or str(user)

    def get_uploaded_by_engineer_name(self, obj):
        if not obj.uploaded_by_engineer:
            return None

        return obj.uploaded_by_engineer.name


# =========================================================
# Visits
# =========================================================
class TicketVisitSerializer(serializers.ModelSerializer):
    visit_status_display = serializers.CharField(
        source="get_visit_status_display", read_only=True
    )
    visited_by_name = serializers.SerializerMethodField()
    visited_by_engineer_name = serializers.SerializerMethodField()
    duration_display = serializers.CharField(read_only=True)

    class Meta:
        model = TicketVisit
        fields = [
            "id",
            "ticket",
            "visited_by",
            "visited_by_name",
            "visited_by_engineer",
            "visited_by_engineer_name",
            "visit_status",
            "visit_status_display",
            "planned_visit_date",
            "check_in_at",
            "check_out_at",
            "duration_display",
            "visit_location",
            "latitude",
            "longitude",
            "remarks",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "visited_by",
            "visited_by_engineer",
            "created_at",
            "updated_at",
        ]

    def get_visited_by_name(self, obj):
        if not obj.visited_by:
            return None

        company = obj.visited_by
        return (
            getattr(company, "company_name", None)
            or getattr(company, "name", None)
            or getattr(company, "email", None)
            or str(company)
        )

    def get_visited_by_engineer_name(self, obj):
        if not obj.visited_by_engineer:
            return None

        return obj.visited_by_engineer.name



# =========================================================
# Assign Engineer (supports In-house + Third-party)
# =========================================================


class AssignEngineerSerializer(serializers.Serializer):
    assigned_engineer = serializers.PrimaryKeyRelatedField(
        queryset=Engineer.objects.filter(is_active=True)
    )
    engineer_type = serializers.ChoiceField(
        choices=Engineer.EngineerType.choices
    )
    service_provider = serializers.PrimaryKeyRelatedField(
        queryset=ServiceProvider.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    planned_visit_date = serializers.DateField(
        required=False,
        allow_null=True,
    )
    expected_resolution_date = serializers.DateField(
        required=False,
        allow_null=True,
    )
    assignment_remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    force = serializers.BooleanField(
        required=False,
        default=False,
    )

    def validate(self, attrs):
        request = self.context["request"]
        ticket = self.context.get("ticket")

        engineer = attrs["assigned_engineer"]
        engineer_type = attrs["engineer_type"]
        service_provider = attrs.get("service_provider")

        company_id = ticket.company_id if ticket else request.user.id

        if engineer.company_id != company_id:
            raise serializers.ValidationError({
                "assigned_engineer": "Engineer does not belong to your company."
            })

        if engineer.engineer_type != engineer_type:
            raise serializers.ValidationError({
                "engineer_type": "Engineer type does not match the selected engineer."
            })

        if engineer_type == Engineer.EngineerType.IN_HOUSE:

            if service_provider:
                raise serializers.ValidationError({
                    "service_provider": "Service provider is not allowed for an in-house engineer."
                })

            attrs["service_provider"] = None

        elif engineer_type == Engineer.EngineerType.THIRD_PARTY:

            service_provider = (
                service_provider or engineer.service_provider
            )

            if not service_provider:
                raise serializers.ValidationError({
                    "service_provider": "Service provider is required for a third-party engineer."
                })

            if service_provider.company_id != company_id:
                raise serializers.ValidationError({
                    "service_provider": "Service provider does not belong to your company."
                })

            if engineer.service_provider_id != service_provider.id:
                raise serializers.ValidationError({
                    "service_provider": "Selected service provider does not match the engineer."
                })

            attrs["service_provider"] = service_provider

        return attrs



# =========================================================
# Visit Check-in
# =========================================================
class TicketVisitCheckInSerializer(serializers.Serializer):
    check_in_at = serializers.DateTimeField(required=False)
    visit_location = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )
    latitude = serializers.DecimalField(
        max_digits=10, decimal_places=7, required=False, allow_null=True
    )
    longitude = serializers.DecimalField(
        max_digits=10, decimal_places=7, required=False, allow_null=True
    )
    remarks = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    images = serializers.ListField(
        child=serializers.ImageField(), required=False, allow_empty=True
    )


# =========================================================
# Visit Check-Out
# =========================================================
class TicketVisitCheckOutSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True, allow_null=True)


# =========================================================
# Resolve Ticket
# =========================================================
class ResolveTicketSerializer(serializers.Serializer):
    resolution_type = serializers.ChoiceField(
        choices=MaintenanceTicket.ResolutionType.choices
    )
    work_performed = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )
    remarks = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    completed_at = serializers.DateTimeField(required=False, allow_null=True)

   
# =========================================================
# SERVICE PROVIDER
# =========================================================
class ServiceProviderSerializer(serializers.ModelSerializer):

    class Meta:
        model = ServiceProvider
        fields = [
            "id",
            "company",
            "name",
            "contact_person",
            "phone",
            "email",
            "address",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "company", "created_at"]


class MaintenanceTestChecklistSerializer(serializers.ModelSerializer):

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True
    )

    class Meta:
        model = MaintenanceTestChecklist
        fields = [
            "id",
            "item_name",
            "status",
            "status_display",
            "remarks",
            "sort_order",
        ]


class MaintenanceTestAttemptSerializer(serializers.ModelSerializer):

    checklist_items = MaintenanceTestChecklistSerializer(
        many=True,
        read_only=True
    )

    total_checklist_items = serializers.SerializerMethodField()
    completed_checklist_items = serializers.SerializerMethodField()
    completion_percentage = serializers.SerializerMethodField()
    tested_by_name = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceTestAttempt
        fields = [
            "id",
            "ticket",
            "test_status",
            "remarks",
            "performed_by",
            "performed_by_engineer",
            "tested_by_name",
            "total_checklist_items",
            "completed_checklist_items",
            "completion_percentage",
            "checklist_items",
            "created_at",
        ]
        read_only_fields = fields

    def get_total_checklist_items(self, obj):
        return obj.checklist_items.count()

    def get_completed_checklist_items(self, obj):
        return obj.checklist_items.filter(
            status__in=[
                MaintenanceTestChecklist.ChecklistStatus.OK,
                MaintenanceTestChecklist.ChecklistStatus.DONE,
                MaintenanceTestChecklist.ChecklistStatus.NOT_REQUIRED,
            ]
        ).count()

    def get_completion_percentage(self, obj):
        total = obj.checklist_items.count()

        if total == 0:
            return 0

        completed = self.get_completed_checklist_items(obj)

        return round((completed / total) * 100, 2)

    def get_tested_by_name(self, obj):
        if obj.performed_by_engineer:
            return obj.performed_by_engineer.name

        if obj.performed_by:
            return obj.performed_by.company_name

        return None


class EngineerAssignmentHistorySerializer(serializers.ModelSerializer):
    engineer_name = serializers.CharField(source="engineer.name", read_only=True)
    engineer_email = serializers.EmailField(source="engineer.email",read_only=True)
    engineer_phone = serializers.CharField(source="engineer.phone",read_only=True)
    engineer_type = serializers.CharField(source="engineer.engineer_type", read_only=True)
    assigned_by_name = serializers.SerializerMethodField()
    assignment_status = serializers.SerializerMethodField()

    class Meta:
        model = EngineerAssignmentHistory
        fields = [
            "id",
            "engineer",
            "engineer_name",
            "engineer_email",
            "engineer_phone",
            "engineer_type",
            "assigned_by",
            "assigned_by_name",
            "assigned_at",
            "unassigned_at",
            "reason",
            "is_current",
            "assignment_status",
        ]

    def get_assigned_by_name(self, obj):
        if not obj.assigned_by:
            return None

        return (
            getattr(obj.assigned_by, "company_name", None)
            or getattr(obj.assigned_by, "name", None)
            or str(obj.assigned_by)
        )

    def get_assignment_status(self, obj):
        first_assignment = (
            EngineerAssignmentHistory.objects.filter(
                ticket_id=obj.ticket_id
            )
            .order_by("assigned_at", "id")
            .first()
        )

        if first_assignment and first_assignment.id == obj.id:
            return "ASSIGNED"

        return "REASSIGNED"

class MaintenanceNotificationListSerializer(serializers.ModelSerializer):
    ticket_number = serializers.CharField(
        source="ticket.ticket_number",
        read_only=True
    )
    engineer_name = serializers.CharField(
        source="engineer.name",
        read_only=True
    )

    class Meta:
        model = MaintenanceNotification
        fields = [
            "id",
            "title",
            "message",
            "event_type",
            "ticket",
            "ticket_number",
            "engineer",
            "engineer_name",
            "is_read",
            "created_at",
        ]
        read_only_fields = fields


class MaintenanceNotificationDetailSerializer(serializers.ModelSerializer):
    ticket_number = serializers.CharField(
        source="ticket.ticket_number",
        read_only=True
    )
    engineer_name = serializers.CharField(
        source="engineer.name",
        read_only=True
    )
    activity = serializers.CharField(
        source="ticket_update.get_event_type_display",
        read_only=True,
        allow_null=True
    )
    remarks = serializers.CharField(
        source="ticket_update.remarks",
        read_only=True,
        allow_null=True
    )
    activity_time = serializers.DateTimeField(
        source="ticket_update.event_at",
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = MaintenanceNotification
        fields = [
            "id",
            "title",
            "message",
            "event_type",
            "ticket",
            "ticket_number",
            "engineer",
            "engineer_name",
            "ticket_update",
            "activity",
            "remarks",
            "activity_time",
            "details",
            "is_read",
            "created_at",
        ]
        read_only_fields = fields