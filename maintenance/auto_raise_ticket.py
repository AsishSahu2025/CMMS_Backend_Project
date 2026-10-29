
import os
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cmms.settings")

import django
django.setup()

from django.contrib.auth import get_user_model
from django.utils import timezone
from maintenance.models import MaintenanceTicket, MaintenanceTicketUpdate
from organizations.models import Company

User = get_user_model()

USER_ID = 1
COMPANY_ID = 8
INTERVAL_SECONDS = 5 * 60

SITE_LOCATION = "Auto Site - Unit 1"
ASSET_NAME = "Auto Test Asset"
ASSET_CODE = "AST-AUTO"

PRIORITY = MaintenanceTicket.Priority.MEDIUM
MAINTENANCE_TYPE = MaintenanceTicket.MaintenanceType.ONSITE
DESCRIPTION_PREFIX = "Auto-generated ticket for testing"


def raise_ticket():
    user = User.objects.get(pk=USER_ID)
    company = Company.objects.get(pk=COMPANY_ID)

    current_time = timezone.now()

    ticket = MaintenanceTicket.objects.create(
        company=company,
        maintenance_type=MAINTENANCE_TYPE,
        site_location=SITE_LOCATION,
        asset_name=ASSET_NAME,
        asset_code=ASSET_CODE,
        priority=PRIORITY,
        description=(
            f"{DESCRIPTION_PREFIX}. "
            f"Raised at {current_time.isoformat()}"
        ),
        status=MaintenanceTicket.Status.OPEN,
        reported_by=user,
        reported_at=current_time,
    )

    MaintenanceTicketUpdate.objects.create(
        ticket=ticket,
        event_type=MaintenanceTicketUpdate.EventType.TICKET_RAISED,
        status_at_event=MaintenanceTicket.Status.OPEN,
        title="Ticket created (auto).",
        remarks="Raised by auto_raise_ticket script.",
        performed_by=user,
        event_at=current_time,
    )

    print(
        f"[{timezone.localtime(current_time)}] "
        f"Raised: {ticket.ticket_number} (id={ticket.id})"
    )

    return ticket


if __name__ == "__main__":
    print(
        f"Auto-raise every {INTERVAL_SECONDS // 60} min "
        f"| user_id={USER_ID} | company_id={COMPANY_ID}"
    )
    print("Ctrl+C to stop.\n")

    while True:
        try:
            raise_ticket()
        except KeyboardInterrupt:
            print("\nAuto-ticket script stopped.")
            break
        except Exception as e:
            print(f"[{timezone.localtime(timezone.now())}] Error: {e}")

        try:
            time.sleep(INTERVAL_SECONDS)
        except KeyboardInterrupt:
            print("\nAuto-ticket script stopped.")
            break
