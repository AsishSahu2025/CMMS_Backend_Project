from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import (
    MaintenanceTicket,
    MaintenanceTicketUpdate,
    EngineerAssignmentHistory,
)


@transaction.atomic
def assign_ticket_to_engineer(
    ticket,
    new_engineer,
    assigned_by,
    reason="",
):
    ticket = MaintenanceTicket.objects.select_for_update().get(pk=ticket.pk)

    now = timezone.now()

    current_assignment = (
        EngineerAssignmentHistory.objects.select_for_update()
        .filter(
            ticket=ticket,
            is_current=True,
        )
        .first()
    )

    if current_assignment:
        if current_assignment.engineer_id == new_engineer.id:
            return current_assignment, False

        current_assignment.is_current = False
        current_assignment.unassigned_at = now

        current_assignment.save(
            update_fields=[
                "is_current",
                "unassigned_at",
            ]
        )

    elif ticket.assigned_engineer_id:

        previous_engineer = ticket.assigned_engineer

        previous_assignment_event = (
            ticket.updates.filter(
                event_type__in=[
                    MaintenanceTicketUpdate.EventType.ASSIGNED,
                    MaintenanceTicketUpdate.EventType.REASSIGNED,
                ]
            )
            .filter(Q(title__icontains=previous_engineer.name))
            .order_by("-event_at", "-id")
            .first()
        )

        original_assigned_at = (
            previous_assignment_event.event_at
            if previous_assignment_event
            else ticket.created_at
        )

        original_assigned_by = (
            previous_assignment_event.performed_by
            if previous_assignment_event and previous_assignment_event.performed_by
            else assigned_by
        )

        recovered_assignment = EngineerAssignmentHistory.objects.create(
            ticket=ticket,
            engineer=previous_engineer,
            assigned_by=original_assigned_by,
            reason="Previous assignment (history recovered)",
            is_current=False,
            unassigned_at=now,
        )

        EngineerAssignmentHistory.objects.filter(pk=recovered_assignment.pk).update(
            assigned_at=original_assigned_at
        )

        if previous_engineer.id == new_engineer.id:
            return None, False

    ticket.assigned_engineer = new_engineer

    ticket.save(
        update_fields=[
            "assigned_engineer",
            "updated_at",
        ]
    )

    assignment = EngineerAssignmentHistory.objects.create(
        ticket=ticket,
        engineer=new_engineer,
        assigned_by=assigned_by,
        reason=reason,
        is_current=True,
    )

    return assignment, True
