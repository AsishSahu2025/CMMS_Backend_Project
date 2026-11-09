from decimal import Decimal
import json

from django.db import transaction
from django.db.models import Count, Q, OuterRef, Prefetch, Subquery
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import request, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.exceptions import PermissionDenied
from components.models import (
    Component,
    ComponentSerial,
    ComponentStockMovement,
    ComponentWarehouseStock,
)
from maintenance.service import assign_ticket_to_engineer
from organizations.models import Company, Engineer
from raw_materials.models import (
    RawMaterial,
    RawMaterialStockMovement,
    RawMaterialUnit,
    RawMaterialWarehouseStock,
)
from warehouses.models import Warehouse
from warehouses.models import Warehouse

from .models import (
    MaintenanceTestAttempt,
    MaintenanceTestChecklist,
    MaintenanceTicket,
    MaintenanceTicketUpdate,
    MaintenanceTicketAttachment,
    ServiceProvider,
    TicketVisit,
    TicketSparePart,
)
from .serializers import (
    MaintenanceTestAttemptSerializer,
    MaintenanceTicketListSerializer,
    MaintenanceTicketSerializer,
    MaintenanceTicketCreateSerializer,
    MaintenanceTicketUpdateSerializer,
    MaintenanceTicketAttachmentSerializer,
    ServiceProviderSerializer,
    TicketVisitCheckOutSerializer,
    TicketVisitSerializer,
    TicketSparePartSerializer,
    AssignEngineerSerializer,
    ResolveTicketSerializer,
    TicketVisitCheckInSerializer,
)

# =========================================================
# Helpers (company + engineer)
# =========================================================


def get_company(request):
    user = request.user
    if isinstance(user, Engineer):
        return user.company
    return user


def company_for_log(request):
    return get_company(request)


def get_ticket_for_user(request, pk, engineer_must_be_assigned=False):
    company = get_company(request)
    ticket = get_object_or_404(MaintenanceTicket, pk=pk, company=company)

    if engineer_must_be_assigned and isinstance(request.user, Engineer):
        if ticket.assigned_engineer_id != request.user.id:
            raise PermissionDenied("This ticket is not assigned to you.")
    return ticket


def _log_update(
    ticket,
    event_type,
    title,
    user,
    remarks="",
    status_at_event=None,
    event_at=None,
):
    if isinstance(user, Engineer):
        company = user.company
        engineer = user
    else:
        company = user
        engineer = None

    return MaintenanceTicketUpdate.objects.create(
        ticket=ticket,
        event_type=event_type,
        title=title,
        remarks=remarks,
        performed_by=company,
        performed_by_engineer=engineer,
        status_at_event=status_at_event or ticket.status,
        event_at=event_at or timezone.now(),
    )


def save_ticket_images(ticket, request, user, document_type, ticket_update=None):
    files = (
        request.FILES.getlist("images")
        or request.FILES.getlist("files")
        or request.FILES.getlist("file")
    )

    created = []

    if isinstance(user, Engineer):
        company = user.company
        engineer = user
    else:
        company = user
        engineer = None

    for uploaded_file in files:
        attachment = MaintenanceTicketAttachment.objects.create(
            ticket=ticket,
            ticket_update=ticket_update,
            file=uploaded_file,
            title=uploaded_file.name,
            document_type=document_type,
            uploaded_by=company,
            uploaded_by_engineer=engineer,
        )
        created.append(attachment)

    return MaintenanceTicketAttachmentSerializer(
        created,
        many=True,
        context={"request": request},
    ).data


# =========================================================
# Overview
# =========================================================
class MaintenanceOverviewAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = get_company(request)
        qs = MaintenanceTicket.objects.filter(company=company)

        if isinstance(request.user, Engineer):
            qs = qs.filter(assigned_engineer=request.user)

        maintenance_type = request.query_params.get("maintenance_type")
        if maintenance_type:
            qs = qs.filter(maintenance_type=maintenance_type.upper())

        total = qs.count()
        solved = qs.filter(status=MaintenanceTicket.Status.RESOLVED).count()
        unresolved = qs.exclude(
            status__in=[
                MaintenanceTicket.Status.RESOLVED,
                MaintenanceTicket.Status.CANCELLED,
            ]
        ).count()

        trend = (
            qs.annotate(day=TruncDate("reported_at"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )

        trend_data = [
            {
                "date": row["day"].isoformat() if row["day"] else None,
                "count": row["count"],
            }
            for row in trend
        ]

        return Response(
            {
                "success": True,
                "message": "Maintenance overview retrieved successfully.",
                "data": {
                    "total_tickets": total,
                    "solved_tickets": solved,
                    "unresolved_tickets": unresolved,
                    "resolution_summary": {
                        "solved": solved,
                        "unresolved": unresolved,
                    },
                    "ticket_generation_trend": trend_data,
                },
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# Ticket list and create
# =========================================================


class MaintenanceTicketListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = get_company(request)

        def event_at_subquery(event_type):
            return (
                MaintenanceTicketUpdate.objects.filter(
                    ticket_id=OuterRef("pk"),
                    event_type=event_type,
                )
                .order_by("-event_at", "-id")
                .values("event_at")[:1]
            )

        qs = (
            MaintenanceTicket.objects.filter(company=company)
            .select_related(
                "assigned_engineer",
                "service_provider",
                "component",
                "raw_material",
                "reported_by",
            )
            .annotate(
                ticket_raised_at=Subquery(
                    event_at_subquery(MaintenanceTicketUpdate.EventType.TICKET_RAISED)
                ),
                under_review_at=Subquery(
                    event_at_subquery(MaintenanceTicketUpdate.EventType.UNDER_REVIEW)
                ),
                engineer_assigned_at=Subquery(
                    event_at_subquery(MaintenanceTicketUpdate.EventType.ASSIGNED)
                ),
                site_check_in_at=Subquery(
                    event_at_subquery(MaintenanceTicketUpdate.EventType.SITE_CHECK_IN)
                ),
                site_check_out_at=Subquery(
                    event_at_subquery(MaintenanceTicketUpdate.EventType.ONSITE_VISIT)
                ),
                diagnosis_started_at=Subquery(
                    event_at_subquery(
                        MaintenanceTicketUpdate.EventType.DIAGNOSIS_STARTED
                    )
                ),
                repair_in_progress_at=Subquery(
                    event_at_subquery(
                        MaintenanceTicketUpdate.EventType.REPAIR_IN_PROGRESS
                    )
                ),
                replace_in_progress_at=Subquery(
                    event_at_subquery(
                        MaintenanceTicketUpdate.EventType.REPLACE_IN_PROGRESS
                    )
                ),
                work_in_progress_at=Subquery(
                    event_at_subquery(
                        MaintenanceTicketUpdate.EventType.WORK_IN_PROGRESS
                    )
                ),
                resolved_at=Subquery(
                    event_at_subquery(MaintenanceTicketUpdate.EventType.RESOLVED)
                ),
                cancelled_at=Subquery(
                    event_at_subquery(MaintenanceTicketUpdate.EventType.CANCELLED)
                ),
            )
            .order_by("-reported_at", "-id")
        )

        if isinstance(request.user, Engineer):
            qs = qs.filter(assigned_engineer_id=request.user.id)

        maintenance_type = request.query_params.get("maintenance_type")
        if maintenance_type:
            qs = qs.filter(maintenance_type=maintenance_type.upper())

        status_param = request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param.upper())

        priority = request.query_params.get("priority")
        if priority:
            qs = qs.filter(priority=priority.upper())

        date = request.query_params.get("date")
        if date:
            qs = qs.filter(reported_at__date=date)

        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        if start_date:
            qs = qs.filter(reported_at__date__gte=start_date)

        if end_date:
            qs = qs.filter(reported_at__date__lte=end_date)

        search = request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(ticket_number__icontains=search)
                | Q(site_location__icontains=search)
                | Q(batch_number__icontains=search)
                | Q(serial_number__icontains=search)
                | Q(component__component_name__icontains=search)
                | Q(component__component_code__icontains=search)
                | Q(raw_material__name__icontains=search)
                | Q(raw_material__code__icontains=search)
            )

        unresolved_statuses = [
            MaintenanceTicket.Status.RESOLVED,
            MaintenanceTicket.Status.CANCELLED,
        ]

        total_qs = qs
        resolved_qs = qs.filter(status=MaintenanceTicket.Status.RESOLVED)
        unresolved_qs = qs.exclude(status__in=unresolved_statuses)

        total_count = total_qs.count()
        resolved_count = resolved_qs.count()
        unresolved_count = unresolved_qs.count()

        total_data = MaintenanceTicketListSerializer(total_qs, many=True).data

        resolved_data = MaintenanceTicketListSerializer(resolved_qs, many=True).data

        unresolved_data = MaintenanceTicketListSerializer(unresolved_qs, many=True).data

        return Response(
            {
                "success": True,
                "message": "Tickets retrieved successfully.",
                "count": {
                    "total": total_count,
                    "resolved": resolved_count,
                    "unresolved": unresolved_count,
                },
                "data": {
                    "total": total_data,
                    "resolved": resolved_data,
                    "unresolved": unresolved_data,
                },
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Engineers cannot raise tickets.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = MaintenanceTicketCreateSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        ticket = serializer.save(
            company=request.user,
            reported_by=request.user,
            status=MaintenanceTicket.Status.RAISED,
        )

        _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.TICKET_RAISED,
            "Ticket created.",
            request.user,
            remarks="Ticket created.",
            status_at_event=MaintenanceTicket.Status.RAISED,
        )

        return Response(
            {
                "success": True,
                "message": "Ticket created successfully.",
                "data": MaintenanceTicketSerializer(
                    ticket,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# Ticket detail
# =========================================================


class MaintenanceTicketDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        ticket = get_ticket_for_user(
            request,
            pk,
            engineer_must_be_assigned=True,
        )

        ticket = (
            MaintenanceTicket.objects.select_related(
                "company",
                "assigned_engineer",
                "assigned_engineer__service_provider",
                "service_provider",
                "component",
                "raw_material",
                "reported_by",
            )
            .prefetch_related(
                "updates",
                "attachments",
                "visits",
                "assignment_history__engineer",
                "assignment_history__assigned_by",
                Prefetch(
                    "spare_parts",
                    queryset=TicketSparePart.objects.select_related(
                        "component",
                        "raw_material",
                        "from_warehouse",
                        "stock_movement",
                        "raw_material_stock_movement",
                    ).prefetch_related(
                        "component_serials",
                        "raw_materials_units",
                    ),
                    to_attr="prefetched_spare_parts",
                ),
            )
            .get(pk=ticket.pk)
        )

        data = MaintenanceTicketSerializer(
            ticket,
            context={"request": request},
        ).data

        return Response(
            {
                "success": True,
                "message": "Ticket retrieved successfully.",
                "data": data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Engineers cannot edit ticket fields.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        ticket = get_ticket_for_user(
            request,
            pk,
            engineer_must_be_assigned=False,
        )

        if "status" in request.data:
            return Response(
                {
                    "success": False,
                    "message": (
                        "Ticket status cannot be changed directly. "
                        "Use the workflow APIs."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = MaintenanceTicketSerializer(
            ticket,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Ticket updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# Assign engineer (company only)
# =========================================================


class AssignEngineerAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Only company can assign engineers.",
                    "data": None,
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

        if ticket.status in (
            MaintenanceTicket.Status.RESOLVED,
            MaintenanceTicket.Status.CANCELLED,
        ):
            return Response(
                {
                    "success": False,
                    "message": "A resolved or cancelled ticket cannot be assigned.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AssignEngineerSerializer(
            data=request.data,
            context={"request": request, "ticket": ticket},
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        force = data.get("force") or str(
            request.query_params.get("force", "")
        ).lower() in ("1", "true", "yes")

        if ticket.assigned_engineer_id and not force:
            return Response(
                {
                    "success": False,
                    "message": "This ticket already has an engineer assigned. Send force=true to re-assign.",
                    "data": {
                        "assigned_engineer": ticket.assigned_engineer_id,
                        "assigned_engineer_name": ticket.assigned_engineer.name,
                        "engineer_type": ticket.engineer_type,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        engineer = data["assigned_engineer"]
        engineer_type = data["engineer_type"]
        service_provider = data.get("service_provider")
        reason = data.get("assignment_remarks") or "Ticket assigned / reassigned"

        if engineer.company_id != ticket.company_id:
            return Response(
                {
                    "success": False,
                    "message": "Selected engineer does not belong to this company.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if engineer.engineer_type != engineer_type:
            return Response(
                {
                    "success": False,
                    "message": "Engineer type does not match the selected engineer.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if engineer_type == Engineer.EngineerType.IN_HOUSE:
            if service_provider:
                return Response(
                    {
                        "success": False,
                        "message": "Service provider is not allowed for an in-house engineer.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            service_provider = None

        elif engineer_type == Engineer.EngineerType.THIRD_PARTY:
            service_provider = (
                service_provider or ticket.service_provider or engineer.service_provider
            )

            if not service_provider:
                return Response(
                    {
                        "success": False,
                        "message": "Service provider is required for a third-party engineer.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if service_provider.company_id != ticket.company_id:
                return Response(
                    {
                        "success": False,
                        "message": "Selected service provider does not belong to this company.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if engineer.service_provider_id != service_provider.id:
                return Response(
                    {
                        "success": False,
                        "message": "Selected engineer does not belong to the selected service provider.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        previous_engineer = ticket.assigned_engineer

        with transaction.atomic():
            assignment, changed = assign_ticket_to_engineer(
                ticket=ticket,
                new_engineer=engineer,
                assigned_by=request.user,
                reason=reason,
            )

            ticket.engineer_type = engineer_type
            ticket.service_provider = service_provider
            ticket.planned_visit_date = data.get("planned_visit_date")
            ticket.expected_resolution_date = data.get("expected_resolution_date")
            ticket.assignment_remarks = data.get("assignment_remarks") or ""

            if ticket.status in (
                MaintenanceTicket.Status.RAISED,
                MaintenanceTicket.Status.UNDER_REVIEW,
            ):
                ticket.status = MaintenanceTicket.Status.ASSIGNED

            ticket.save(
                update_fields=[
                    "engineer_type",
                    "service_provider",
                    "planned_visit_date",
                    "expected_resolution_date",
                    "assignment_remarks",
                    "status",
                    "updated_at",
                ]
            )

            if changed:
                if previous_engineer and previous_engineer.id != engineer.id:
                    _log_update(
                        ticket,
                        MaintenanceTicketUpdate.EventType.REASSIGNED,
                        f"Reassigned from {previous_engineer.name} to {engineer.name}",
                        request.user,
                        remarks=reason,
                        status_at_event=ticket.status,
                    )

                elif not previous_engineer:
                    _log_update(
                        ticket,
                        MaintenanceTicketUpdate.EventType.ASSIGNED,
                        f"Assigned to {engineer.name} ({engineer_type})",
                        request.user,
                        remarks=reason,
                        status_at_event=ticket.status,
                    )

            planned = data.get("planned_visit_date")
            if planned:
                visit = (
                    TicketVisit.objects.filter(ticket=ticket)
                    .exclude(visit_status=TicketVisit.VisitStatus.COMPLETED)
                    .order_by("-id")
                    .first()
                )

                if visit:
                    if visit.visit_status == TicketVisit.VisitStatus.SCHEDULED:
                        visit.planned_visit_date = planned
                        visit.visit_location = ticket.site_location
                        visit.save(
                            update_fields=[
                                "planned_visit_date",
                                "visit_location",
                                "updated_at",
                            ]
                        )

                else:
                    TicketVisit.objects.create(
                        ticket=ticket,
                        visited_by=request.user,
                        visit_status=TicketVisit.VisitStatus.SCHEDULED,
                        planned_visit_date=planned,
                        visit_location=ticket.site_location,
                    )

        ticket.refresh_from_db()

        return Response(
            {
                "success": True,
                "message": (
                    "Ticket reassigned successfully."
                    if previous_engineer and previous_engineer.id != engineer.id
                    else "Engineer assigned successfully."
                ),
                "data": MaintenanceTicketSerializer(
                    ticket,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# Visit check-in (assigned engineer or company)
# =========================================================


class TicketVisitCheckInAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        if ticket.status in (
            MaintenanceTicket.Status.RESOLVED,
            MaintenanceTicket.Status.CANCELLED,
        ):
            return Response(
                {
                    "success": False,
                    "message": "A resolved or cancelled ticket cannot be checked in.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = TicketVisitCheckInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        visit = TicketVisit.objects.filter(ticket=ticket).order_by("-id").first()

        if visit and visit.visit_status == TicketVisit.VisitStatus.CHECKED_IN:
            return Response(
                {
                    "success": False,
                    "message": "You are already checked in for this ticket.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        engineer = request.user if isinstance(request.user, Engineer) else None

        if not visit or visit.visit_status == TicketVisit.VisitStatus.COMPLETED:
            visit = TicketVisit(ticket=ticket, visited_by=company)

        visit.visited_by = company
        visit.visited_by_engineer = engineer
        visit.visit_status = TicketVisit.VisitStatus.CHECKED_IN
        visit.check_in_at = data.get("check_in_at") or timezone.now()
        visit.check_out_at = None
        visit.visit_location = data.get("visit_location") or ticket.site_location

        if data.get("latitude") is not None:
            visit.latitude = data["latitude"]

        if data.get("longitude") is not None:
            visit.longitude = data["longitude"]

        if data.get("remarks"):
            visit.remarks = data["remarks"]

        visit.save()

        if ticket.status in (
            MaintenanceTicket.Status.RAISED,
            MaintenanceTicket.Status.ASSIGNED,
            MaintenanceTicket.Status.UNDER_REVIEW,
            MaintenanceTicket.Status.UNRESOLVED,
        ):
            ticket.status = MaintenanceTicket.Status.IN_PROGRESS
            ticket.save(update_fields=["status", "updated_at"])

        update = _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.SITE_CHECK_IN,
            "Site check-in",
            request.user,
            remarks=data.get("remarks") or "",
            status_at_event=ticket.status,
        )

        images = save_ticket_images(
            ticket,
            request,
            request.user,
            MaintenanceTicketAttachment.DocumentType.BEFORE,
            ticket_update=update,
        )

        return Response(
            {
                "success": True,
                "message": "Check-in recorded successfully.",
                "data": {
                    "visit": TicketVisitSerializer(
                        visit, context={"request": request}
                    ).data,
                    "images": images,
                },
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
# Diagnosis submission (assigned engineer only)
# =======================================================
class TicketDiagnosisAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        if ticket.status != MaintenanceTicket.Status.IN_PROGRESS:
            return Response(
                {
                    "success": False,
                    "message": "Ticket must be IN_PROGRESS before diagnosis.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not ticket.updates.filter(
            event_type=MaintenanceTicketUpdate.EventType.SITE_CHECK_IN
        ).exists():
            return Response(
                {"success": False, "message": "Please complete check-in first."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        observed_condition = request.data.get("observed_condition", "").strip()
        root_cause = request.data.get("root_cause", "").strip()
        issue_category = request.data.get("issue_category", "").strip()
        priority = request.data.get("priority", "").strip()
        diagnosis_remarks = request.data.get("diagnosis_remarks", "").strip()

        if not observed_condition:
            return Response(
                {"success": False, "message": "Observed condition is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not root_cause:
            return Response(
                {"success": False, "message": "Root cause / Diagnosis is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        update_fields = []

        if issue_category:
            issue_category_field = MaintenanceTicket._meta.get_field("issue_category")
            allowed_categories = [choice[0] for choice in issue_category_field.choices]

            if issue_category not in allowed_categories:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid issue category.",
                        "allowed_values": allowed_categories,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            ticket.issue_category = issue_category
            update_fields.append("issue_category")

        if priority:
            priority_field = MaintenanceTicket._meta.get_field("priority")
            allowed_priorities = [choice[0] for choice in priority_field.choices]

            if priority not in allowed_priorities:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid priority.",
                        "allowed_values": allowed_priorities,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            ticket.priority = priority
            update_fields.append("priority")

        if update_fields:
            ticket.save(update_fields=update_fields)

        details = (
            f"Observed Condition: {observed_condition}\n"
            f"Root Cause / Diagnosis: {root_cause}\n"
            f"Issue Category: {issue_category or ticket.issue_category or ''}\n"
            f"Priority: {priority or ticket.priority or ''}\n"
            f"Diagnosis Remarks: {diagnosis_remarks}"
        )

        update = _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.DIAGNOSIS_STARTED,
            "Diagnosis completed",
            request.user,
            remarks=details,
        )

        images = save_ticket_images(
            ticket,
            request,
            request.user,
            MaintenanceTicketAttachment.DocumentType.DIAGNOSIS,
            ticket_update=update,
        )

        return Response(
            {
                "success": True,
                "message": "Diagnosis submitted successfully.",
                "data": {
                    "diagnosis": MaintenanceTicketUpdateSerializer(update).data,
                    "images": images,
                    "observed_condition": observed_condition,
                    "root_cause": root_cause,
                    "issue_category": ticket.issue_category,
                    "priority": ticket.priority,
                    "diagnosis_remarks": diagnosis_remarks,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ========================================================
# Work submission (assigned engineer only)
# ========================================================
class TicketWorkAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        if ticket.status != MaintenanceTicket.Status.IN_PROGRESS:
            return Response(
                {
                    "success": False,
                    "message": "Ticket must be IN_PROGRESS before submitting work. Check in again if the ticket is unresolved.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not ticket.updates.filter(
            event_type=MaintenanceTicketUpdate.EventType.DIAGNOSIS_STARTED
        ).exists():
            return Response(
                {"success": False, "message": "Please complete diagnosis first."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        work_type = (request.data.get("work_type") or "").upper()
        work_description = (request.data.get("work_description") or "").strip()
        remarks = (request.data.get("remarks") or "").strip()

        if work_type not in ["REPAIR", "REPLACEMENT"]:
            return Response(
                {
                    "success": False,
                    "message": "Work type must be REPAIR or REPLACEMENT.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not work_description:
            return Response(
                {"success": False, "message": "Work description is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event_type = (
            MaintenanceTicketUpdate.EventType.REPAIR_IN_PROGRESS
            if work_type == "REPAIR"
            else MaintenanceTicketUpdate.EventType.REPLACE_IN_PROGRESS
        )

        details = (
            f"Work Type: {work_type}\n"
            f"Work Description: {work_description}\n"
            f"Remarks: {remarks}"
        )

        ticket.work_performed = work_description
        ticket.save(update_fields=["work_performed", "updated_at"])

        update = _log_update(
            ticket,
            event_type,
            f"{work_type} work submitted",
            request.user,
            remarks=details,
            status_at_event=ticket.status,
        )

        images = save_ticket_images(
            ticket,
            request,
            request.user,
            MaintenanceTicketAttachment.DocumentType.WORK,
            ticket_update=update,
        )

        return Response(
            {
                "success": True,
                "message": "Work details submitted successfully.",
                "data": {
                    "work": MaintenanceTicketUpdateSerializer(update).data,
                    "images": images,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# Testing submission (assigned engineer only)
# =========================================================
class TicketTestAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def parse_json_list(self, value, field_name):
        if value in [None, ""]:
            return []

        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                raise serializers.ValidationError({field_name: "Enter valid JSON."})

        if not isinstance(value, list):
            raise serializers.ValidationError({field_name: "Must be a JSON array."})

        if not all(isinstance(item, dict) for item in value):
            raise serializers.ValidationError(
                {field_name: "Every item must be an object."}
            )

        return value

    def post(self, request, pk):

        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)

        if ticket.status != MaintenanceTicket.Status.IN_PROGRESS:
            return Response(
                {
                    "success": False,
                    "message": "Ticket must be IN_PROGRESS before testing.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        work_events = [
            MaintenanceTicketUpdate.EventType.REPAIR_IN_PROGRESS,
            MaintenanceTicketUpdate.EventType.REPLACE_IN_PROGRESS,
        ]

        if not ticket.updates.filter(event_type__in=work_events).exists():
            return Response(
                {
                    "success": False,
                    "message": "Please submit Work first.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        test_status = str(request.data.get("test_status", "")).strip().upper()

        remarks = request.data.get("remarks", "")

        if remarks is None:
            remarks = ""

        if not isinstance(remarks, str):
            return Response(
                {
                    "success": False,
                    "message": "Test remarks must be text.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if test_status not in [
            MaintenanceTestAttempt.TestStatus.PASS,
            MaintenanceTestAttempt.TestStatus.FAIL,
        ]:
            return Response(
                {
                    "success": False,
                    "message": "Test status must be PASS or FAIL.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            checklist_data = self.parse_json_list(
                request.data.get("checklist"), "checklist"
            )
        except serializers.ValidationError as exc:
            return Response(
                {
                    "success": False,
                    "message": "Invalid checklist data.",
                    "data": exc.detail,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not checklist_data:
            return Response(
                {
                    "success": False,
                    "message": "At least one checklist item is required.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        allowed_statuses = [
            choice[0] for choice in MaintenanceTestChecklist.ChecklistStatus.choices
        ]

        checklist_items = []

        for index, item in enumerate(checklist_data):

            item_name = str(item.get("item_name", "")).strip()

            item_status = str(item.get("status", "")).strip().upper()

            item_remarks = item.get("remarks", "")

            if item_remarks is None:
                item_remarks = ""

            sort_order = item.get("sort_order", index + 1)

            if not item_name:
                return Response(
                    {
                        "success": False,
                        "message": f"Checklist item {index + 1}: item_name is required.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if item_status not in allowed_statuses:
                return Response(
                    {
                        "success": False,
                        "message": f"Checklist item {index + 1}: invalid status.",
                        "data": {"allowed_statuses": allowed_statuses},
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not isinstance(item_remarks, str):
                return Response(
                    {
                        "success": False,
                        "message": f"Invalid remarks for checklist item {index + 1}.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                sort_order = int(sort_order)
            except (TypeError, ValueError):
                return Response(
                    {
                        "success": False,
                        "message": f"Invalid sort_order for checklist item {index + 1}.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            checklist_items.append(
                {
                    "item_name": item_name,
                    "status": item_status,
                    "remarks": item_remarks,
                    "sort_order": sort_order,
                }
            )

        has_failed = any(
            item["status"] == MaintenanceTestChecklist.ChecklistStatus.FAILED
            for item in checklist_items
        )

        if test_status == MaintenanceTestAttempt.TestStatus.PASS and has_failed:
            return Response(
                {
                    "success": False,
                    "message": "Test cannot PASS while any checklist item is FAILED.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not request.FILES:
            return Response(
                {
                    "success": False,
                    "message": "At least one test photo is required.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        company = company_for_log(request)

        performed_by = None
        performed_by_engineer = None

        if hasattr(user, "engineer_type"):
            performed_by_engineer = user
        else:
            performed_by = company

        event_type = (
            MaintenanceTicketUpdate.EventType.TEST_PASSED
            if test_status == MaintenanceTestAttempt.TestStatus.PASS
            else MaintenanceTicketUpdate.EventType.TEST_FAILED
        )

        details = f"Test Status: {test_status}\n" f"Remarks: {remarks}"

        with transaction.atomic():

            attempt = MaintenanceTestAttempt.objects.create(
                ticket=ticket,
                test_status=test_status,
                remarks=remarks,
                performed_by=performed_by,
                performed_by_engineer=performed_by_engineer,
            )

            MaintenanceTestChecklist.objects.bulk_create(
                [
                    MaintenanceTestChecklist(
                        test_attempt=attempt,
                        item_name=item["item_name"],
                        status=item["status"],
                        remarks=item["remarks"],
                        sort_order=item["sort_order"],
                    )
                    for item in checklist_items
                ]
            )

            if test_status == MaintenanceTestAttempt.TestStatus.FAIL:
                ticket.status = MaintenanceTicket.Status.UNRESOLVED

                ticket.save(update_fields=["status", "updated_at"])

            update = _log_update(
                ticket,
                event_type,
                f"Testing {test_status}",
                user,
                remarks=details,
                status_at_event=ticket.status,
            )

            images = save_ticket_images(
                ticket,
                request,
                user,
                MaintenanceTicketAttachment.DocumentType.TEST,
                ticket_update=update,
            )

        attempt = MaintenanceTestAttempt.objects.prefetch_related(
            "checklist_items"
        ).get(pk=attempt.pk)

        return Response(
            {
                "success": True,
                "message": f"Testing {test_status.lower()} successfully recorded.",
                "data": {
                    "test_attempt": MaintenanceTestAttemptSerializer(attempt).data,
                    "timeline": MaintenanceTicketUpdateSerializer(update).data,
                    "images": images,
                    "ticket_status": ticket.status,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ========================================================
# Ticket completion (assigned engineer only)
# ========================================================
class TicketCompleteAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)

        if ticket.status == MaintenanceTicket.Status.RESOLVED:
            return Response(
                {
                    "success": False,
                    "message": "This ticket is already resolved.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if ticket.status == MaintenanceTicket.Status.CANCELLED:
            return Response(
                {
                    "success": False,
                    "message": "Cancelled tickets cannot be completed.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if ticket.status != MaintenanceTicket.Status.IN_PROGRESS:
            return Response(
                {
                    "success": False,
                    "message": "Ticket must be IN_PROGRESS before completion.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not request.FILES:
            return Response(
                {
                    "success": False,
                    "message": "At least one completion image is required.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        latest_attempt = (
            ticket.test_attempts.prefetch_related("checklist_items")
            .order_by("-created_at", "-id")
            .first()
        )

        if not latest_attempt:
            return Response(
                {
                    "success": False,
                    "message": "Please complete testing first.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if latest_attempt.test_status != MaintenanceTestAttempt.TestStatus.PASS:
            return Response(
                {
                    "success": False,
                    "message": "Testing failed. Please perform the required work and test again.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        checklist_items = latest_attempt.checklist_items.all()

        if not checklist_items.exists():
            return Response(
                {
                    "success": False,
                    "message": "Test checklist is missing.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        failed_items = checklist_items.filter(
            status=MaintenanceTestChecklist.ChecklistStatus.FAILED
        )

        if failed_items.exists():
            return Response(
                {
                    "success": False,
                    "message": "Failed checklist items must be corrected before resolving the ticket.",
                    "data": {
                        "failed_items": list(
                            failed_items.values("id", "item_name", "status")
                        )
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ResolveTicketSerializer(
            data=request.data, context={"request": request}
        )

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Invalid completion details.",
                    "data": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data

        with transaction.atomic():
            ticket.status = MaintenanceTicket.Status.RESOLVED
            ticket.resolution_type = data["resolution_type"]
            ticket.work_performed = data.get("work_performed") or ticket.work_performed
            ticket.remarks = data.get("remarks") or ticket.remarks
            ticket.completed_at = data.get("completed_at") or timezone.now()

            ticket.save(
                update_fields=[
                    "status",
                    "resolution_type",
                    "work_performed",
                    "remarks",
                    "completed_at",
                    "updated_at",
                ]
            )

            update = _log_update(
                ticket,
                MaintenanceTicketUpdate.EventType.RESOLVED,
                "Maintenance completed",
                request.user,
                remarks=(data.get("remarks") or data.get("work_performed") or ""),
                status_at_event=MaintenanceTicket.Status.RESOLVED,
            )

            images = save_ticket_images(
                ticket,
                request,
                request.user,
                MaintenanceTicketAttachment.DocumentType.AFTER,
                ticket_update=update,
            )

        ticket.refresh_from_db()

        latest_attempt = MaintenanceTestAttempt.objects.prefetch_related(
            "checklist_items"
        ).get(pk=latest_attempt.pk)

        return Response(
            {
                "success": True,
                "message": "Maintenance completed successfully.",
                "data": {
                    "ticket": MaintenanceTicketSerializer(
                        ticket, context={"request": request}
                    ).data,
                    "latest_test": MaintenanceTestAttemptSerializer(
                        latest_attempt
                    ).data,
                    "completion": MaintenanceTicketUpdateSerializer(update).data,
                    "images": images,
                },
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# Visit check-out
# =========================================================
class TicketVisitCheckOutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)

        visit = TicketVisit.objects.filter(ticket=ticket).order_by("-id").first()

        if not visit:
            return Response(
                {
                    "success": False,
                    "message": "No visit found for this ticket.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not visit.check_in_at:
            return Response(
                {
                    "success": False,
                    "message": "Check-in is required before check-out.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if visit.visit_status == TicketVisit.VisitStatus.COMPLETED:
            return Response(
                {
                    "success": False,
                    "message": "This visit is already completed.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = TicketVisitCheckOutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        visit.check_out_at = timezone.now()
        visit.visit_status = TicketVisit.VisitStatus.COMPLETED

        if "remarks" in data:
            visit.remarks = data["remarks"]

        visit.save(
            update_fields=[
                "check_out_at",
                "visit_status",
                "remarks",
            ]
        )

        _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.ONSITE_VISIT,
            "Site check-out",
            request.user,
            remarks=visit.remarks or "",
            status_at_event=ticket.status,
            event_at=visit.check_out_at,
        )

        return Response(
            {
                "success": True,
                "message": "Check-out recorded successfully.",
                "data": TicketVisitSerializer(visit).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# Add timeline / remark update
# =========================================================
class TicketAddUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        event_type = request.data.get(
            "event_type",
            MaintenanceTicketUpdate.EventType.REMARK,
        )
        title = request.data.get("title") or event_type
        remarks = request.data.get("remarks") or ""

        allowed_events = {
            MaintenanceTicketUpdate.EventType.REMARK,
            MaintenanceTicketUpdate.EventType.UNDER_REVIEW,
            MaintenanceTicketUpdate.EventType.CANCELLED,
        }

        if event_type not in allowed_events:
            return Response(
                {
                    "success": False,
                    "message": "This endpoint accepts only REMARK, UNDER_REVIEW, or CANCELLED events. Use the dedicated workflow APIs for other events.",
                    "data": {"allowed_event_types": list(allowed_events)},
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if "status" in request.data:
            return Response(
                {
                    "success": False,
                    "message": "Do not send status here. Status is updated automatically from the event type.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if event_type in (
            MaintenanceTicketUpdate.EventType.UNDER_REVIEW,
            MaintenanceTicketUpdate.EventType.CANCELLED,
        ) and isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Only the company can review or cancel a ticket.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        if event_type == MaintenanceTicketUpdate.EventType.UNDER_REVIEW:
            if ticket.status != MaintenanceTicket.Status.RAISED:
                return Response(
                    {
                        "success": False,
                        "message": "Only a RAISED ticket can move to UNDER_REVIEW.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ticket.status = MaintenanceTicket.Status.UNDER_REVIEW
            ticket.save(update_fields=["status", "updated_at"])

        elif event_type == MaintenanceTicketUpdate.EventType.CANCELLED:
            if ticket.status in (
                MaintenanceTicket.Status.RESOLVED,
                MaintenanceTicket.Status.CANCELLED,
            ):
                return Response(
                    {
                        "success": False,
                        "message": "This ticket is already in a terminal status.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ticket.status = MaintenanceTicket.Status.CANCELLED
            ticket.save(update_fields=["status", "updated_at"])

        update = _log_update(
            ticket,
            event_type,
            title,
            request.user,
            remarks=remarks,
            status_at_event=ticket.status,
        )

        return Response(
            {
                "success": True,
                "message": "Update added successfully.",
                "data": MaintenanceTicketUpdateSerializer(update).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# Attachments
# =========================================================
class TicketAttachmentListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        qs = ticket.attachments.all()
        serializer = MaintenanceTicketAttachmentSerializer(
            qs, many=True, context={"request": request}
        )
        return Response(
            {
                "success": True,
                "message": "Attachments retrieved successfully.",
                "count": qs.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)

        if isinstance(request.user, Engineer):
            uploaded_by = request.user.company
            uploaded_by_engineer = request.user
        else:
            uploaded_by = request.user
            uploaded_by_engineer = None

        files = request.FILES.getlist("files") or request.FILES.getlist("file")

        if not files:
            return Response(
                {"success": False, "message": "No file provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        doc_type = (
            request.data.get("document_type")
            or MaintenanceTicketAttachment.DocumentType.OTHER
        )

        valid_doc_types = dict(MaintenanceTicketAttachment.DocumentType.choices)

        if doc_type not in valid_doc_types:
            return Response(
                {
                    "success": False,
                    "message": "Invalid document type.",
                    "data": {"allowed_types": list(valid_doc_types.keys())},
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        ticket_update_id = request.data.get("ticket_update_id")
        ticket_update = None

        if ticket_update_id:
            ticket_update = get_object_or_404(
                MaintenanceTicketUpdate,
                pk=ticket_update_id,
                ticket=ticket,
            )

        created = []

        with transaction.atomic():
            for uploaded_file in files:
                attachment = MaintenanceTicketAttachment.objects.create(
                    ticket=ticket,
                    ticket_update=ticket_update,
                    file=uploaded_file,
                    title=getattr(uploaded_file, "name", "") or "",
                    document_type=doc_type,
                    uploaded_by=uploaded_by,
                    uploaded_by_engineer=uploaded_by_engineer,
                )

                created.append(attachment)

        return Response(
            {
                "success": True,
                "message": f"{len(created)} attachment(s) uploaded.",
                "data": MaintenanceTicketAttachmentSerializer(
                    created,
                    many=True,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# Spare parts
# =========================================================


class TicketSparePartListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_unit_codes(self, request, field_name):
        if hasattr(request.data, "getlist"):
            values = request.data.getlist(field_name)
        else:
            values = request.data.get(field_name, [])

        if isinstance(values, str):
            values = [values]

        codes = []

        for value in values:
            codes.extend(code.strip() for code in str(value).split(",") if code.strip())

        return list(dict.fromkeys(codes))

    def get(self, request, pk):
        ticket = get_ticket_for_user(
            request,
            pk,
            engineer_must_be_assigned=True,
        )

        qs = ticket.spare_parts.select_related(
            "component",
            "raw_material",
            "from_warehouse",
            "stock_movement",
            "raw_material_stock_movement",
        ).prefetch_related(
            "component_serials",
            "raw_materials_units",
        )

        serializer = TicketSparePartSerializer(qs, many=True)

        return Response(
            {
                "success": True,
                "message": "Spare parts retrieved successfully.",
                "count": qs.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request, pk):
        ticket = get_ticket_for_user(
            request,
            pk,
            engineer_must_be_assigned=True,
        )

        company = get_company(request)

        component_id = request.data.get("component")
        raw_material_id = request.data.get("raw_material")
        warehouse_id = request.data.get("from_warehouse")
        remarks = request.data.get("remarks", "")

        if not warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse is mandatory.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if bool(component_id) == bool(raw_material_id):
            return Response(
                {
                    "success": False,
                    "message": (
                        "Provide either component or raw_material " "(exactly one)."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        warehouse = get_object_or_404(
            Warehouse,
            pk=warehouse_id,
            company=company,
        )

        if component_id:
            try:
                quantity = int(request.data.get("quantity", 1))

                if quantity <= 0:
                    raise ValueError

            except (TypeError, ValueError):
                return Response(
                    {
                        "success": False,
                        "message": "Quantity must be a positive integer.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            component = get_object_or_404(
                Component,
                pk=component_id,
                company=company,
            )

            stock = (
                ComponentWarehouseStock.objects.select_for_update()
                .filter(
                    component=component,
                    warehouse=warehouse,
                )
                .first()
            )

            available = stock.available_quantity if stock else 0

            if not stock or available < quantity:
                return Response(
                    {
                        "success": False,
                        "message": (
                            f"Insufficient stock. Available: {available}, "
                            f"requested: {quantity}."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serial_numbers = self.get_unit_codes(
                request,
                "serial_numbers",
            )

            if not serial_numbers:
                serial_numbers = self.get_unit_codes(
                    request,
                    "serial_number",
                )

            if serial_numbers and len(serial_numbers) != quantity:
                return Response(
                    {
                        "success": False,
                        "message": (
                            f"Number of serials ({len(serial_numbers)}) "
                            f"must match quantity ({quantity})."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serial_queryset = ComponentSerial.objects.select_for_update().filter(
                company=company,
                component=component,
                warehouse=warehouse,
                status=ComponentSerial.Status.AVAILABLE,
                is_active=True,
            )

            if serial_numbers:
                serials = list(serial_queryset.filter(serial_number__in=serial_numbers))

                found_serials = {serial.serial_number for serial in serials}

                invalid_serials = [
                    number for number in serial_numbers if number not in found_serials
                ]

                if invalid_serials:
                    return Response(
                        {
                            "success": False,
                            "message": (
                                "Some serials are not AVAILABLE "
                                "in the selected warehouse."
                            ),
                            "invalid_serial_numbers": invalid_serials,
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            else:
                serials = list(serial_queryset.order_by("id")[:quantity])

                if len(serials) < quantity:
                    return Response(
                        {
                            "success": False,
                            "message": (
                                f"Not enough AVAILABLE serials. "
                                f"Found: {len(serials)}, "
                                f"requested: {quantity}."
                            ),
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            movement = ComponentStockMovement.objects.create(
                company=company,
                component=component,
                movement_type=(ComponentStockMovement.MovementType.STOCK_OUT),
                from_warehouse=warehouse,
                to_warehouse=None,
                quantity=quantity,
                transaction_date=timezone.now(),
                remarks=(
                    f"Used in ticket {ticket.ticket_number}. " f"{remarks}"
                ).strip(),
            )

            for serial in serials:
                serial.status = ComponentSerial.Status.ISSUED
                serial.stock_movement = movement

            ComponentSerial.objects.bulk_update(
                serials,
                ["status", "stock_movement", "updated_at"],
            )

            spare = TicketSparePart.objects.create(
                ticket=ticket,
                component=component,
                raw_material=None,
                quantity=quantity,
                from_warehouse=warehouse,
                stock_movement=movement,
                raw_material_stock_movement=None,
                remarks=remarks,
            )

            spare.component_serials.set(serials)

        else:
            raw_material = get_object_or_404(
                RawMaterial,
                pk=raw_material_id,
                company=company,
            )

            stock = (
                RawMaterialWarehouseStock.objects.select_for_update()
                .filter(
                    raw_material=raw_material,
                    warehouse=warehouse,
                )
                .first()
            )

            if not stock:
                return Response(
                    {
                        "success": False,
                        "message": "Raw material stock not found.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            unit_codes = self.get_unit_codes(
                request,
                "unit_codes",
            )

            if not unit_codes:
                return Response(
                    {
                        "success": False,
                        "message": "At least one unit_code is required.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            units = list(
                RawMaterialUnit.objects.select_for_update()
                .filter(
                    raw_material=raw_material,
                    warehouse_stock=stock,
                    status=RawMaterialUnit.Status.AVAILABLE,
                    unit_code__in=unit_codes,
                )
                .order_by("id")
            )

            found_codes = {unit.unit_code for unit in units}

            invalid_codes = [code for code in unit_codes if code not in found_codes]

            if invalid_codes:
                return Response(
                    {
                        "success": False,
                        "message": (
                            "Some raw material units are not AVAILABLE "
                            "in the selected warehouse."
                        ),
                        "invalid_unit_codes": invalid_codes,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            issued_quantity = sum(
                (unit.quantity for unit in units),
                Decimal("0"),
            )

            if issued_quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": ("Issued quantity must be greater than zero."),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            available = Decimal(str(stock.available_quantity))

            if issued_quantity > available:
                return Response(
                    {
                        "success": False,
                        "message": (
                            f"Insufficient stock. Available: {available}, "
                            f"requested: {issued_quantity}."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            movement = RawMaterialStockMovement.objects.create(
                company=company,
                raw_material=raw_material,
                movement_type=(RawMaterialStockMovement.MovementType.STOCK_OUT),
                from_warehouse=warehouse,
                to_warehouse=None,
                quantity=issued_quantity,
                transaction_date=timezone.now().date(),
                remarks=(
                    f"Used in ticket {ticket.ticket_number}. " f"{remarks}"
                ).strip(),
                status=RawMaterialStockMovement.Status.COMPLETED,
            )

            stock.quantity = Decimal(str(stock.quantity)) - issued_quantity

            if stock.reserved_quantity > stock.quantity:
                stock.reserved_quantity = stock.quantity

            stock.save(
                update_fields=[
                    "quantity",
                    "reserved_quantity",
                    "updated_at",
                ]
            )

            for unit in units:
                unit.status = RawMaterialUnit.Status.ISSUED

            RawMaterialUnit.objects.bulk_update(
                units,
                ["status", "updated_at"],
            )

            spare = TicketSparePart.objects.create(
                ticket=ticket,
                component=None,
                raw_material=raw_material,
                quantity=issued_quantity,
                from_warehouse=warehouse,
                stock_movement=None,
                raw_material_stock_movement=movement,
                remarks=remarks,
            )

            spare.raw_materials_units.set(units)

        spare = (
            TicketSparePart.objects.select_related(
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
            .get(pk=spare.pk)
        )

        return Response(
            {
                "success": True,
                "message": "Spare part added successfully.",
                "data": TicketSparePartSerializer(
                    spare,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# SERVICE PROVIDER (company only)
# =========================================================
class ServiceProviderListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_company(self, request):
        if isinstance(request.user, Engineer):
            raise PermissionDenied("Only company can manage service providers.")
        return get_object_or_404(Company, pk=request.user.pk)

    def get(self, request):
        company = self.get_company(request)
        providers = ServiceProvider.objects.filter(company=company).order_by(
            "-created_at"
        )
        is_active = request.query_params.get("is_active")
        if is_active is not None:
            if is_active.lower() in ["true", "1"]:
                providers = providers.filter(is_active=True)
            elif is_active.lower() in ["false", "0"]:
                providers = providers.filter(is_active=False)

        serializer = ServiceProviderSerializer(providers, many=True)
        return Response(
            {
                "success": True,
                "message": "Service providers fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        company = self.get_company(request)
        serializer = ServiceProviderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(company=company)
        return Response(
            {
                "success": True,
                "message": "Service provider added successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


class ServiceProviderDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, pk):
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Only company can view service providers.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        provider = get_object_or_404(
            ServiceProvider,
            pk=pk,
            company_id=request.user.pk,
        )

        serializer = ServiceProviderSerializer(provider)

        return Response(
            {
                "success": True,
                "message": "Service provider fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Only company can update service providers.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        provider = get_object_or_404(
            ServiceProvider,
            pk=pk,
            company_id=request.user.pk,
        )

        serializer = ServiceProviderSerializer(
            provider,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Service provider updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):
        return self.put(request, pk)
