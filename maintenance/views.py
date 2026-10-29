from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import MultiPartParser, FormParser

from .models import (
    MaintenanceTicket,
    MaintenanceTicketUpdate,
    MaintenanceTicketAttachment,
    TicketVisit,
    TicketSparePart,
)
from .serializers import (
    MaintenanceTicketSerializer,
    MaintenanceTicketListSerializer,
    MaintenanceTicketCreateSerializer,
    MaintenanceTicketUpdateSerializer,
    MaintenanceTicketAttachmentSerializer,
    TicketVisitSerializer,
    TicketSparePartSerializer,
    AssignEngineerSerializer,
    ResolveTicketSerializer,
    TicketVisitCheckInSerializer,
)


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
        qs = MaintenanceTicket.objects.filter(company=request.user)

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
        qs = (
            MaintenanceTicket.objects.filter(company=request.user)
            .select_related(
                "assigned_engineer",
                "component",
                "raw_material",
                "reported_by",
            )
            .order_by("-reported_at", "-id")
        )

        maintenance_type = request.query_params.get("maintenance_type")
        if maintenance_type:
            qs = qs.filter(maintenance_type=maintenance_type.upper())

        status_param = request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param.upper())

        priority = request.query_params.get("priority")
        if priority:
            qs = qs.filter(priority=priority.upper())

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

        unresolved_only = request.query_params.get("unresolved")
        if unresolved_only in ("1", "true", "True"):
            qs = qs.exclude(
                status__in=[
                    MaintenanceTicket.Status.RESOLVED,
                    MaintenanceTicket.Status.CANCELLED,
                ]
            )

        serializer = MaintenanceTicketListSerializer(qs, many=True)

        return Response(
            {
                "success": True,
                "message": "Tickets retrieved successfully.",
                "count": qs.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = MaintenanceTicketCreateSerializer(data=request.data)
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

    def get_object(self, pk, user):
        return get_object_or_404(
            MaintenanceTicket.objects.select_related(
                "company",
                "assigned_engineer",
                "component",
                "raw_material",
                "reported_by",
            ),
            pk=pk,
            company=user,
        )

    def get(self, request, pk):
        ticket = self.get_object(pk, request.user)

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
        ticket = self.get_object(pk, request.user)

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
# Assign engineer
# =========================================================
class AssignEngineerAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

        serializer = AssignEngineerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        ticket.assigned_engineer = data["assigned_engineer"]
        ticket.engineer_type = data["engineer_type"]
        ticket.planned_visit_date = data.get("planned_visit_date")
        ticket.expected_resolution_date = data.get("expected_resolution_date")
        ticket.assignment_remarks = data.get("assignment_remarks") or ""
        ticket.status = MaintenanceTicket.Status.ASSIGNED

        ticket.save(
            update_fields=[
                "assigned_engineer",
                "engineer_type",
                "planned_visit_date",
                "expected_resolution_date",
                "assignment_remarks",
                "status",
                "updated_at",
            ]
        )

        eng_name = getattr(
            data["assigned_engineer"],
            "email",
            None,
        ) or str(data["assigned_engineer"])

        _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.ASSIGNED,
            f"Assigned to {eng_name} ({data['engineer_type']})",
            request.user,
            remarks=data.get("assignment_remarks") or "",
            status_at_event=MaintenanceTicket.Status.ASSIGNED,
        )

        if data.get("planned_visit_date"):
            TicketVisit.objects.create(
                ticket=ticket,
                visited_by=data["assigned_engineer"],
                visit_status=TicketVisit.VisitStatus.SCHEDULED,
                planned_visit_date=data["planned_visit_date"],
                visit_location=ticket.site_location,
            )

        return Response(
            {
                "success": True,
                "message": "Engineer assigned successfully.",
                "data": MaintenanceTicketSerializer(
                    ticket,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# Visit check-in
# =========================================================
class TicketVisitCheckInAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

        serializer = TicketVisitCheckInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        visit = TicketVisit.objects.filter(ticket=ticket).order_by("-id").first()

        if not visit:
            visit = TicketVisit(
                ticket=ticket,
                visited_by=request.user,
            )

        visit.visited_by = request.user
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
            request.user,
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
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

        visit = TicketVisit.objects.filter(ticket=ticket).order_by("-id").first()

        if not visit:
            return Response(
                {
                    "success": False,
                    "message": "No visit found for this ticket.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        visit.check_out_at = request.data.get("check_out_at") or timezone.now()
        visit.visit_status = TicketVisit.VisitStatus.COMPLETED

        if request.data.get("remarks"):
            visit.remarks = request.data.get("remarks")

        visit.save()

        _log_update(
            ticket,
            MaintenanceTicketUpdate.EventType.ONSITE_VISIT,
            "Site check-out",
            request.user,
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
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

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
            valid_statuses = dict(MaintenanceTicket.Status.choices)

            if new_status.upper() not in valid_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid ticket status.",
                        "data": {
                            "allowed_statuses": list(valid_statuses.keys())
                        },
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            ticket.status = new_status.upper()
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
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

        qs = ticket.attachments.all()

        serializer = MaintenanceTicketAttachmentSerializer(
            qs,
            many=True,
            context={"request": request},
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
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

        files = request.FILES.getlist("files") or request.FILES.getlist("file")

        if not files and request.FILES.get("file"):
            files = [request.FILES.get("file")]

        if not files:
            return Response(
                {
                    "success": False,
                    "message": "No file provided.",
                },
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
                uploaded_by=request.user,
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
# Spare parts: Component or Raw Material
# =========================================================
class TicketSparePartListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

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
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

        serializer = TicketSparePartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        spare = serializer.save(ticket=ticket)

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
# Resolve ticket
# =========================================================
class ResolveTicketAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ticket = get_object_or_404(
            MaintenanceTicket,
            pk=pk,
            company=request.user,
        )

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
            request.user,
            remarks=data.get("work_performed") or data.get("remarks") or "",
            status_at_event=MaintenanceTicket.Status.RESOLVED,
        )

        return Response(
            {
                "success": True,
                "message": "Ticket resolved successfully.",
                "data": MaintenanceTicketSerializer(
                    ticket,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )
