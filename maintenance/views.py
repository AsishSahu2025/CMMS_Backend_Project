from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import PermissionDenied
from django.db.models import Q, OuterRef, Subquery
from organizations.models import Company, Engineer

from .models import (
    MaintenanceTicket,
    MaintenanceTicketUpdate,
    MaintenanceTicketAttachment,
    ServiceProvider,
    TicketVisit,
    TicketSparePart,
)
from .serializers import (
    MaintenanceTicketSerializer,
    MaintenanceTicketListSerializer,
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
    ticket, event_type, title, performed_by, remarks=None, status_at_event=None
):
    return MaintenanceTicketUpdate.objects.create(
        ticket=ticket,
        event_type=event_type,
        status_at_event=status_at_event or ticket.status,
        title=title,
        remarks=remarks or "",
        performed_by=performed_by,
        event_at=timezone.now(),
    )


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
        print("========== ENGINEER AUTH DEBUG ==========")
        print("REQUEST USER:", request.user)
        print("USER CLASS:", request.user.__class__)
        print("USER ID:", request.user.id)
        print("IS ENGINEER:", isinstance(request.user, Engineer))
        print("ENGINEER ID:", request.user.id if isinstance(request.user, Engineer) else None)
        print("========================================")

        company = get_company(request)

        assignment_date = MaintenanceTicketUpdate.objects.filter(
            ticket_id=OuterRef("pk"),
            event_type=MaintenanceTicketUpdate.EventType.ASSIGNED
        ).order_by("event_at", "id").values("event_at")[:1]

        qs = MaintenanceTicket.objects.filter(
            company=company
        ).select_related(
            "assigned_engineer",
            "component",
            "raw_material",
            "reported_by",
        ).annotate(
            engineer_assigned_at=Subquery(assignment_date)
        ).order_by("-reported_at", "-id")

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
        resolved_qs = qs.filter(
            status=MaintenanceTicket.Status.RESOLVED
        )
        unresolved_qs = qs.exclude(
            status__in=unresolved_statuses
        )

        total_data = MaintenanceTicketListSerializer(
            total_qs, many=True
        ).data

        resolved_data = MaintenanceTicketListSerializer(
            resolved_qs, many=True
        ).data

        unresolved_data = MaintenanceTicketListSerializer(
            unresolved_qs, many=True
        ).data

        return Response(
            {
                "success": True,
                "message": "Tickets retrieved successfully.",
                "count": {
                    "total": total_qs.count(),
                    "resolved": resolved_qs.count(),
                    "unresolved": unresolved_qs.count(),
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
                    "message": "Engineers cannot raise tickets."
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
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        ticket = MaintenanceTicket.objects.select_related(
            "company",
            "assigned_engineer",
            "assigned_engineer__service_provider",
            "service_provider",
            "component",
            "raw_material",
            "reported_by",
        ).get(pk=ticket.pk)

        data = MaintenanceTicketSerializer(
            ticket,
            context={"request": request},
        ).data

        data["updates"] = MaintenanceTicketUpdateSerializer(
            ticket.updates.all().order_by("event_at", "id"),
            many=True,
        ).data

        data["attachments"] = MaintenanceTicketAttachmentSerializer(
            ticket.attachments.all(),
            many=True,
            context={"request": request},
        ).data

        data["visits"] = TicketVisitSerializer(
            ticket.visits.all(),
            many=True,
        ).data

        data["spare_parts"] = TicketSparePartSerializer(
            ticket.spare_parts.select_related(
                "component",
                "raw_material",
                "from_warehouse",
                "stock_movement",
                "raw_material_stock_movement",
            ),
            many=True,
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
                {"success": False, "message": "Engineers cannot edit ticket fields."},
                status=status.HTTP_403_FORBIDDEN,
            )

        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=False)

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
                {"success": False, "message": "Only company can assign engineers."},
                status=status.HTTP_403_FORBIDDEN,
            )

        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

        serializer = AssignEngineerSerializer(
            data=request.data,
            context={"request": request},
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
                        "assigned_engineer_name": getattr(
                            ticket.assigned_engineer, "name", None
                        ),
                        "engineer_type": ticket.engineer_type,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        engineer = data["assigned_engineer"]
        engineer_type = data["engineer_type"]
        service_provider = data.get("service_provider")

        if engineer.company_id != ticket.company_id:
            return Response(
                {
                    "success": False,
                    "message": "Selected engineer does not belong to this company.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            ticket.assigned_engineer = engineer
            ticket.engineer_type = engineer_type
            ticket.service_provider = service_provider
            ticket.planned_visit_date = data.get("planned_visit_date")
            ticket.expected_resolution_date = data.get("expected_resolution_date")
            ticket.assignment_remarks = data.get("assignment_remarks") or ""
            ticket.status = MaintenanceTicket.Status.ASSIGNED
            ticket.save(
                update_fields=[
                    "assigned_engineer",
                    "engineer_type",
                    "service_provider",
                    "planned_visit_date",
                    "expected_resolution_date",
                    "assignment_remarks",
                    "status",
                    "updated_at",
                ]
            )

            eng_name = getattr(engineer, "name", None) or str(engineer)
            _log_update(
                ticket,
                MaintenanceTicketUpdate.EventType.ASSIGNED,
                f"Assigned to {eng_name} ({engineer_type})",
                request.user,
                remarks=data.get("assignment_remarks") or "",
                status_at_event=MaintenanceTicket.Status.ASSIGNED,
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
                    visit.planned_visit_date = planned
                    visit.visit_location = ticket.site_location
                    visit.visit_status = TicketVisit.VisitStatus.SCHEDULED
                    visit.visited_by = request.user
                    visit.save(
                        update_fields=[
                            "planned_visit_date",
                            "visit_location",
                            "visit_status",
                            "visited_by",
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

        return Response(
            {
                "success": True,
                "message": "Engineer assigned successfully.",
                "data": MaintenanceTicketSerializer(
                    ticket, context={"request": request}
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# Visit check-in (assigned engineer or company)
# =========================================================
class TicketVisitCheckInAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        serializer = TicketVisitCheckInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        visit = TicketVisit.objects.filter(ticket=ticket).order_by("-id").first()

        if not visit:
            visit = TicketVisit(ticket=ticket, visited_by=company)

        visit.visited_by = company
        visit.visit_status = TicketVisit.VisitStatus.CHECKED_IN
        visit.check_in_at = data.get("check_in_at") or timezone.now()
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
        ):
            ticket.status = MaintenanceTicket.Status.IN_PROGRESS
            ticket.save(update_fields=["status", "updated_at"])

        _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.SITE_CHECK_IN,
            "Site check-in",
            company,
            remarks=data.get("remarks") or "",
            status_at_event=ticket.status,
        )

        return Response(
            {
                "success": True,
                "message": "Check-in recorded successfully.",
                "data": TicketVisitSerializer(visit).data,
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
        company = company_for_log(request)

        visit = TicketVisit.objects.filter(ticket=ticket).order_by("-id").first()

        if not visit:
            return Response(
                {"success": False, "message": "No visit found for this ticket."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not visit.check_in_at:
            return Response(
                {"success": False, "message": "Check-in is required before check-out."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if visit.visit_status == TicketVisit.VisitStatus.COMPLETED:
            return Response(
                {"success": False, "message": "This visit is already completed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = TicketVisitCheckOutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        visit.check_out_at = data.get("check_out_at") or timezone.now()
        visit.visit_status = TicketVisit.VisitStatus.COMPLETED
        if "remarks" in data:
            visit.remarks = data["remarks"]
        visit.save()

        _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.ONSITE_VISIT,
            "Site check-out",
            company,
            remarks=visit.remarks or "",
            status_at_event=ticket.status,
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
        new_status = request.data.get("status")

        if event_type not in dict(MaintenanceTicketUpdate.EventType.choices):
            return Response(
                {
                    "success": False,
                    "message": "Invalid event type.",
                    "data": {
                        "allowed_event_types": list(
                            dict(MaintenanceTicketUpdate.EventType.choices).keys()
                        )
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if new_status:
            if isinstance(request.user, Engineer):
                return Response(
                    {
                        "success": False,
                        "message": "Engineers cannot change ticket status via update. Use resolve.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )
            valid_statuses = dict(MaintenanceTicket.Status.choices)
            if new_status.upper() not in valid_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid ticket status.",
                        "data": {"allowed_statuses": list(valid_statuses.keys())},
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ticket.status = new_status.upper()
            ticket.save(update_fields=["status", "updated_at"])

        update = _log_update(
            ticket,
            event_type,
            title,
            company,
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
        company = company_for_log(request)

        files = request.FILES.getlist("files") or request.FILES.getlist("file")
        if not files and request.FILES.get("file"):
            files = [request.FILES.get("file")]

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

        created = []
        for uploaded_file in files:
            attachment = MaintenanceTicketAttachment.objects.create(
                ticket=ticket,
                file=uploaded_file,
                title=getattr(uploaded_file, "name", "") or "",
                document_type=doc_type,
                uploaded_by=company,
            )
            created.append(attachment)

        return Response(
            {
                "success": True,
                "message": f"{len(created)} attachment(s) uploaded.",
                "data": MaintenanceTicketAttachmentSerializer(
                    created, many=True, context={"request": request}
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# Spare parts
# =========================================================
class TicketSparePartListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        qs = ticket.spare_parts.select_related(
            "component",
            "raw_material",
            "from_warehouse",
            "stock_movement",
            "raw_material_stock_movement",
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

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        serializer = TicketSparePartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        spare = serializer.save(ticket=ticket)
        return Response(
            {
                "success": True,
                "message": "Spare part added successfully.",
                "data": TicketSparePartSerializer(
                    spare, context={"request": request}
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# Resolve ticket
# =========================================================
class ResolveTicketAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        serializer = ResolveTicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        ticket.status = MaintenanceTicket.Status.RESOLVED
        ticket.resolution_type = data["resolution_type"]
        ticket.work_performed = data.get("work_performed") or ""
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

        _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.RESOLVED,
            f"Ticket resolved - {data['resolution_type']}",
            company,
            remarks=data.get("work_performed") or data.get("remarks") or "",
            status_at_event=MaintenanceTicket.Status.RESOLVED,
        )

        return Response(
            {
                "success": True,
                "message": "Ticket resolved successfully.",
                "data": MaintenanceTicketSerializer(
                    ticket, context={"request": request}
                ).data,
            },
            status=status.HTTP_200_OK,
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
