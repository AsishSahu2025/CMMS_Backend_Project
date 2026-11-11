
from maintenance.models import MaintenanceNotification, MaintenanceTicketUpdate


def create_maintenance_notification(ticket, event_type, engineer=None, details=None):

    event_labels = {
        "ASSIGNED": "New ticket assigned",
        "REASSIGNED": "Engineer assignment",
        "SITE_CHECK_IN": "Engineer activity",
        "SITE_CHECK_OUT": "Engineer activity",
        "DIAGNOSIS_STARTED": "Engineer activity",
        "REPAIR_IN_PROGRESS": "Engineer activity",
        "REPLACE_IN_PROGRESS": "Engineer activity",
        "TEST_PASSED": "Engineer activity",
        "TEST_FAILED": "Engineer activity",
        "RESOLVED": "Ticket update",
    }

    if event_type == MaintenanceTicketUpdate.EventType.ONSITE_VISIT:
        event_type = MaintenanceNotification.EventType.SITE_CHECK_OUT

    engineer_name = engineer.name if engineer else "Engineer"

    return MaintenanceNotification.objects.create(
        company=ticket.company,
        ticket=ticket,
        engineer=engineer,
        event_type=event_type,
        title=event_labels.get(event_type, "Maintenance update"),
        message=f"{ticket.ticket_number} - {engineer_name}",
        details=details or {},
    )
