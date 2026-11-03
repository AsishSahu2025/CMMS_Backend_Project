from django.db import transaction
from django.db.models import Count, Q, OuterRef, Subquery
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import PermissionDenied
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


def save_ticket_images(ticket, request, user, document_type):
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

        total_data = MaintenanceTicketSerializer(
            total_qs, many=True, context={"request": request}
        ).data

        resolved_data = MaintenanceTicketSerializer(
            resolved_qs, many=True, context={"request": request}
        ).data

        unresolved_data = MaintenanceTicketSerializer(
            unresolved_qs, many=True, context={"request": request}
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
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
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
                "spare_parts__component",
                "spare_parts__raw_material",
                "spare_parts__from_warehouse",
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
                {"success": False, "message": "Engineers cannot edit ticket fields."},
                status=status.HTTP_403_FORBIDDEN,
            )

        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=False)

        if "status" in request.data:
            return Response(
                {
                    "success": False,
                    "message": "Ticket status cannot be changed directly. Use the workflow APIs.",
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
                {"success": False, "message": "Only company can assign engineers."},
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
                {"success": False, "message": "A resolved or cancelled ticket cannot be assigned."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if ticket.status not in (
            MaintenanceTicket.Status.RAISED,
            MaintenanceTicket.Status.UNDER_REVIEW,
            MaintenanceTicket.Status.ASSIGNED,
            MaintenanceTicket.Status.UNRESOLVED,
        ):
            return Response(
                {"success": False, "message": "Engineer can be assigned only to a raised, under-review, assigned, or unresolved ticket."},
                status=status.HTTP_400_BAD_REQUEST,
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
                    visit.visited_by_engineer = None

                    visit.save(
                        update_fields=[
                            "planned_visit_date",
                            "visit_location",
                            "visit_status",
                            "visited_by",
                            "visited_by_engineer",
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
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        if ticket.status in (
            MaintenanceTicket.Status.RESOLVED,
            MaintenanceTicket.Status.CANCELLED,
        ):
            return Response(
                {"success": False, "message": "A resolved or cancelled ticket cannot be checked in."},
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

        images = save_ticket_images(
            ticket,
            request,
            request.user,
            MaintenanceTicketAttachment.DocumentType.BEFORE,
        )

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
                {"success": False, "message": "Ticket must be IN_PROGRESS before diagnosis."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not ticket.updates.filter(
            event_type=MaintenanceTicketUpdate.EventType.SITE_CHECK_IN
        ).exists():
            return Response(
                {"success": False, "message": "Please complete check-in first."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        diagnosis = request.data.get("diagnosis")
        fault_description = request.data.get("fault_description")
        root_cause = request.data.get("root_cause")
        recommended_action = request.data.get("recommended_action")
        remarks = request.data.get("remarks", "")

        if not diagnosis:
            return Response(
                {"success": False, "message": "Diagnosis is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        details = (
            f"Diagnosis: {diagnosis}\n"
            f"Fault Description: {fault_description or ''}\n"
            f"Root Cause: {root_cause or ''}\n"
            f"Recommended Action: {recommended_action or ''}\n"
            f"Remarks: {remarks}"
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
        )

        return Response(
            {
                "success": True,
                "message": "Diagnosis submitted successfully.",
                "data": {
                    "diagnosis": MaintenanceTicketUpdateSerializer(update).data,
                    "images": images,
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
                {"success": False, "message": "Ticket must be IN_PROGRESS before submitting work. Check in again if the ticket is unresolved."},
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
        work_description = request.data.get("work_description")
        remarks = request.data.get("remarks", "")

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
        )

        images = save_ticket_images(
            ticket,
            request,
            request.user,
            MaintenanceTicketAttachment.DocumentType.WORK,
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
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        if ticket.status != MaintenanceTicket.Status.IN_PROGRESS:
            return Response(
                {"success": False, "message": "Ticket must be IN_PROGRESS before testing."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        work_events = [
            MaintenanceTicketUpdate.EventType.REPAIR_IN_PROGRESS,
            MaintenanceTicketUpdate.EventType.REPLACE_IN_PROGRESS,
        ]

        if not ticket.updates.filter(event_type__in=work_events).exists():
            return Response(
                {"success": False, "message": "Please submit Work first."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        test_procedure = request.data.get("test_procedure")
        test_result = request.data.get("test_result")
        test_status = (request.data.get("test_status") or "").upper()
        remarks = request.data.get("remarks", "")

        if not test_procedure or not test_result:
            return Response(
                {
                    "success": False,
                    "message": "Test procedure and result are required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if test_status not in ["PASS", "FAIL"]:
            return Response(
                {
                    "success": False,
                    "message": "Test status must be PASS or FAIL.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        event_type = (
            MaintenanceTicketUpdate.EventType.TEST_PASSED
            if test_status == "PASS"
            else MaintenanceTicketUpdate.EventType.TEST_FAILED
        )

        details = (
            f"Test Status: {test_status}\n"
            f"Test Procedure: {test_procedure}\n"
            f"Test Result: {test_result}\n"
            f"Remarks: {remarks}"
        )

        if test_status == "FAIL":
            ticket.status = MaintenanceTicket.Status.UNRESOLVED
            ticket.save(update_fields=["status", "updated_at"])

        update = _log_update(
            ticket,
            event_type,
            f"Testing {test_status}",
            request.user,
            remarks=details,
            status_at_event=ticket.status,
        )

        images = save_ticket_images(
            ticket,
            request,
            request.user,
            MaintenanceTicketAttachment.DocumentType.TEST,
        )

        return Response(
            {
                "success": True,
                "message": f"Testing {test_status.lower()} successfully recorded.",
                "data": {
                    "test": MaintenanceTicketUpdateSerializer(update).data,
                    "images": images,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ========================================================
# Ticket completion (assigned engineer only)
# ========================================================
class TicketCompleteAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        ticket = get_ticket_for_user(request, pk, engineer_must_be_assigned=True)
        company = company_for_log(request)

        if ticket.status == MaintenanceTicket.Status.RESOLVED:
            return Response(
                {"success": False, "message": "This ticket is already resolved."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if ticket.status == MaintenanceTicket.Status.CANCELLED:
            return Response(
                {"success": False, "message": "Cancelled tickets cannot be completed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if ticket.status != MaintenanceTicket.Status.IN_PROGRESS:
            return Response(
                {"success": False, "message": "Ticket must be IN_PROGRESS and have a passed test before completion."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        latest_test = (
            ticket.updates.filter(
                event_type__in=[
                    MaintenanceTicketUpdate.EventType.TEST_PASSED,
                    MaintenanceTicketUpdate.EventType.TEST_FAILED,
                ]
            )
            .order_by("-event_at", "-id")
            .first()
        )

        if not latest_test:
            return Response(
                {"success": False, "message": "Please complete testing first."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if latest_test.event_type != MaintenanceTicketUpdate.EventType.TEST_PASSED:
            return Response(
                {
                    "success": False,
                    "message": "Testing failed. Please perform the work and test again.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ResolveTicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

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
            remarks=data.get("remarks") or data.get("work_performed") or "",
            status_at_event=MaintenanceTicket.Status.RESOLVED,
        )

        images = save_ticket_images(
            ticket,
            request,
            request.user,
            MaintenanceTicketAttachment.DocumentType.AFTER,
        )

        return Response(
            {
                "success": True,
                "message": "Maintenance completed successfully.",
                "data": {
                    "ticket": MaintenanceTicketSerializer(
                        ticket,
                        context={"request": request},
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
                {"success": False, "message": "Do not send status here. Status is updated automatically from the event type."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if event_type in (
            MaintenanceTicketUpdate.EventType.UNDER_REVIEW,
            MaintenanceTicketUpdate.EventType.CANCELLED,
        ) and isinstance(request.user, Engineer):
            return Response(
                {"success": False, "message": "Only the company can review or cancel a ticket."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if event_type == MaintenanceTicketUpdate.EventType.UNDER_REVIEW:
            if ticket.status != MaintenanceTicket.Status.RAISED:
                return Response(
                    {"success": False, "message": "Only a RAISED ticket can move to UNDER_REVIEW."},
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
                    {"success": False, "message": "This ticket is already in a terminal status."},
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
                uploaded_by=uploaded_by,
                uploaded_by_engineer=uploaded_by_engineer,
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
