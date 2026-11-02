from rest_framework import serializers
from django.contrib.auth import get_user_model
from components.models import ComponentSerial
from raw_materials.models import RawMaterialUnit
from organizations.models import Engineer

from .models import (
    MaintenanceTicket,
    MaintenanceTicketUpdate,
    MaintenanceTicketAttachment,
    TicketVisit,
    TicketSparePart,
    ServiceProvider,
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
# Ticket List
# =========================================================
class MaintenanceTicketListSerializer(serializers.ModelSerializer):
    assigned_engineer_name = serializers.SerializerMethodField()

    raised_date = serializers.DateTimeField(
        source="reported_at",
        read_only=True
    )

    engineer_assigned_date = serializers.DateTimeField(
        source="engineer_assigned_at",
        read_only=True,
        allow_null=True
    )

    engineer_type_display = serializers.CharField(
        source="get_engineer_type_display", read_only=True, default=None
    )
    priority_display = serializers.CharField(
        source="get_priority_display", read_only=True
    )
    status_display = serializers.CharField(
        source="get_status_display", read_only=True
    )
    customer_name = serializers.CharField(
        source="company.name", read_only=True, default=None
    )
    maintenance_type_display = serializers.CharField(
        source="get_maintenance_type_display", read_only=True, default=None
    )
    component_name = serializers.CharField(
        source="component.component_name", read_only=True, default=None
    )
    component_code = serializers.CharField(
        source="component.component_code", read_only=True, default=None
    )
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True, default=None
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True, default=None
    )
    service_provider_name = serializers.CharField(
        source="service_provider.name", read_only=True, default=None
    )

    class Meta:
        model = MaintenanceTicket
        fields = [
            "id",
            "ticket_number",
            "maintenance_type",
            "maintenance_type_display",
            "company",
            "customer_name",
            "site_location",
            "component",
            "component_name",
            "component_code",
            "raw_material",
            "raw_material_name",
            "raw_material_code",
            "batch_number",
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
            "reported_at",
            "raised_date",
            "engineer_assigned_date",
            "completed_at",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)

        if instance.component_id:
            data.pop("raw_material", None)
            data.pop("raw_material_name", None)
            data.pop("raw_material_code", None)
        elif instance.raw_material_id:
            data.pop("component", None)
            data.pop("component_name", None)
            data.pop("component_code", None)

        return data

    def get_assigned_engineer_name(self, obj):
        if not obj.assigned_engineer:
            return None

        eng = obj.assigned_engineer
        return getattr(eng, "name", None) or str(eng)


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
            "serial_number": {"required": False, "allow_null": True, "allow_blank": True},
            "batch_number": {"required": False, "allow_null": True, "allow_blank": True},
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
            raise serializers.ValidationError({
                "component": "Select either a component or a raw material, not both."
            })

        if not component and not raw_material:
            raise serializers.ValidationError({
                "component": "Either component or raw material is required."
            })

        company = self.context["request"].user

        if component:
            if component.company_id != company.id:
                raise serializers.ValidationError({
                    "component": "Selected component does not belong to your company."
                })

            if serial_number:
                component_serial = ComponentSerial.objects.filter(
                    company=company,
                    component=component,
                    serial_number=serial_number,
                    is_active=True,
                ).first()

                if not component_serial:
                    raise serializers.ValidationError({
                        "serial_number": (
                            "Serial does not exist for this component. "
                            "Use unit serial (e.g. AUTO-0001-000001), not component_code."
                        )
                    })

                if component_serial.status != ComponentSerial.Status.ISSUED:
                    raise serializers.ValidationError({
                        "serial_number": (
                            f"Serial must be ISSUED (in field). "
                            f"Current status: {component_serial.status}."
                        )
                    })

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
                    raise serializers.ValidationError({
                        "component": (
                            "No ISSUED serial found for this component. "
                            "Issue stock (goods issue) first, or pass serial_number."
                        )
                    })

                attrs["serial_number"] = component_serial.serial_number
                attrs["batch_number"] = component_serial.batch_number

        if raw_material:
            if raw_material.company_id != company.id:
                raise serializers.ValidationError({
                    "raw_material": "Selected raw material does not belong to your company."
                })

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
                    raise serializers.ValidationError({
                        "serial_number": (
                            "Unit code does not exist for this raw material."
                        )
                    })

                attrs["serial_number"] = raw_unit.unit_code
                attrs["batch_number"] = (
                    attrs.get("batch_number")
                    or (raw_unit.receipt.batch_number if raw_unit.receipt_id else None)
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
                    raise serializers.ValidationError({
                        "raw_material": "No available unit found for this raw material."
                    })

                attrs["serial_number"] = raw_unit.unit_code
                attrs["batch_number"] = (
                    raw_unit.receipt.batch_number if raw_unit.receipt_id else None
                )

        return attrs


# =========================================================
# Ticket Detail / Update
# =========================================================
class MaintenanceTicketSerializer(serializers.ModelSerializer):
    assigned_engineer_details = serializers.SerializerMethodField()
    service_provider_details = serializers.SerializerMethodField()
    reported_by_name = serializers.SerializerMethodField()
    customer_name = serializers.CharField(
        source="company.name", read_only=True, default=None
    )
    priority_display = serializers.CharField(
        source="get_priority_display", read_only=True
    )
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    resolution_type_display = serializers.CharField(
        source="get_resolution_type_display", read_only=True, default=None
    )
    component_name = serializers.CharField(
        source="component.component_name", read_only=True, default=None
    )
    component_code = serializers.CharField(
        source="component.component_code", read_only=True, default=None
    )
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True, default=None
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True, default=None
    )
    maintenance_type_display = serializers.CharField(
        source="get_maintenance_type_display", read_only=True, default=None
    )

    class Meta:
        model = MaintenanceTicket
        fields = [
            "id",
            "ticket_number",
            "maintenance_type",
            "maintenance_type_display",
            "company",
            "customer_name",
            "site_location",
            "component",
            "component_name",
            "component_code",
            "raw_material",
            "raw_material_name",
            "raw_material_code",
            "serial_number",
            "batch_number",
            "issue_category",
            "priority",
            "priority_display",
            "status",
            "status_display",
            "resolution_type",
            "resolution_type_display",
            "sla_level",
            "description",
            "work_performed",
            "remarks",
            "assigned_engineer_details",
            "service_provider_details",
            "planned_visit_date",
            "expected_resolution_date",
            "assignment_remarks",
            "contact_person",
            "contact_no",
            "contact_email",
            "reported_by",
            "reported_by_name",
            "reported_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "ticket_number",
            "company",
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

    def to_representation(self, instance):
        data = super().to_representation(instance)

        if instance.component_id:
            data.pop("raw_material", None)
            data.pop("raw_material_name", None)
            data.pop("raw_material_code", None)
        elif instance.raw_material_id:
            data.pop("component", None)
            data.pop("component_name", None)
            data.pop("component_code", None)

        return data

    def validate(self, attrs):
        component = attrs.get(
            "component", self.instance.component if self.instance else None
        )
        raw_material = attrs.get(
            "raw_material", self.instance.raw_material if self.instance else None
        )

        if component is not None and raw_material is not None:
            raise serializers.ValidationError(
                {"component": "Select either a component or a raw material, not both."}
            )

        if component is None and raw_material is None:
            raise serializers.ValidationError(
                {"component": "Either component or raw material is required."}
            )

        return attrs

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
            "is_active": getattr(eng, "is_active", None),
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


# =========================================================
# Timeline / Updates
# =========================================================
class MaintenanceTicketUpdateSerializer(serializers.ModelSerializer):
    event_type_display = serializers.CharField(
        source="get_event_type_display", read_only=True
    )
    performed_by_name = serializers.SerializerMethodField()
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
            "event_at",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_performed_by_name(self, obj):
        if not obj.performed_by:
            return None
        user = obj.performed_by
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
            "created_at",
        ]
        read_only_fields = ["id", "uploaded_by", "created_at"]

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
        return getattr(user, "get_full_name", lambda: None)() or getattr(
            user, "email", str(user)
        )


# =========================================================
# Visits
# =========================================================
class TicketVisitSerializer(serializers.ModelSerializer):
    visit_status_display = serializers.CharField(
        source="get_visit_status_display", read_only=True
    )
    visited_by_name = serializers.SerializerMethodField()
    duration_display = serializers.CharField(read_only=True)

    class Meta:
        model = TicketVisit
        fields = [
            "id",
            "ticket",
            "visited_by",
            "visited_by_name",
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
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_visited_by_name(self, obj):
        if not obj.visited_by:
            return None
        user = obj.visited_by
        return getattr(user, "get_full_name", lambda: None)() or getattr(
            user, "email", str(user)
        )


# =========================================================
# Spare Parts
# =========================================================
class TicketSparePartSerializer(serializers.ModelSerializer):
    component_name = serializers.CharField(
        source="component.component_name", read_only=True, default=None
    )
    component_code = serializers.CharField(
        source="component.component_code", read_only=True, default=None
    )
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True, default=None
    )
    raw_material_code = serializers.CharField(
        source="raw_material.code", read_only=True, default=None
    )
    warehouse_name = serializers.CharField(
        source="from_warehouse.name", read_only=True, default=None
    )

    class Meta:
        model = TicketSparePart
        fields = [
            "id",
            "ticket",
            "component",
            "component_name",
            "component_code",
            "raw_material",
            "raw_material_name",
            "raw_material_code",
            "part_name",
            "part_code",
            "quantity",
            "from_warehouse",
            "warehouse_name",
            "stock_movement",
            "raw_material_stock_movement",
            "remarks",
            "created_at",
        ]
        read_only_fields = ["id", "ticket", "created_at"]

    def validate(self, attrs):
        component = attrs.get("component", getattr(self.instance, "component", None))
        raw_material = attrs.get(
            "raw_material", getattr(self.instance, "raw_material", None)
        )

        if component is not None and raw_material is not None:
            raise serializers.ValidationError(
                {"asset": "Select either a component or a raw material, not both."}
            )

        if component is None and raw_material is None:
            raise serializers.ValidationError(
                {"asset": "Select either a component or a raw material."}
            )

        return attrs


# =========================================================
# Assign Engineer (supports In-house + Third-party)
# =========================================================
class AssignEngineerSerializer(serializers.Serializer):
    assigned_engineer = serializers.PrimaryKeyRelatedField(
        queryset=Engineer.objects.filter(is_active=True)
    )
    engineer_type = serializers.ChoiceField(choices=Engineer.EngineerType.choices)
    service_provider = serializers.PrimaryKeyRelatedField(
        queryset=ServiceProvider.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    planned_visit_date = serializers.DateField(required=False, allow_null=True)
    expected_resolution_date = serializers.DateField(required=False, allow_null=True)
    assignment_remarks = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )
    force = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        request = self.context["request"]
        engineer = attrs["assigned_engineer"]
        engineer_type = attrs["engineer_type"]
        service_provider = attrs.get("service_provider")

        if engineer.company_id != request.user.id:
            raise serializers.ValidationError(
                {"assigned_engineer": "Engineer does not belong to your company."}
            )

        if engineer.engineer_type != engineer_type:
            raise serializers.ValidationError(
                {"engineer_type": "Engineer type does not match the selected engineer."}
            )

        if engineer_type == Engineer.EngineerType.IN_HOUSE:
            if service_provider:
                raise serializers.ValidationError(
                    {
                        "service_provider": "Service provider is not required for an in-house engineer."
                    }
                )
            attrs["service_provider"] = None

        if engineer_type == Engineer.EngineerType.THIRD_PARTY:
            if not service_provider:
                raise serializers.ValidationError(
                    {
                        "service_provider": "Service provider is required for a third-party engineer."
                    }
                )
            if engineer.service_provider_id != service_provider.id:
                raise serializers.ValidationError(
                    {
                        "service_provider": "Selected service provider does not match the engineer."
                    }
                )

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


# =========================================================
# Visit Check-Out
# =========================================================
class TicketVisitCheckOutSerializer(serializers.Serializer):
    check_out_at = serializers.DateTimeField(required=False, allow_null=True)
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
