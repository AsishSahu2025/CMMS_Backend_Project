
import os
import sys
import time
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cmms.settings")

import django
django.setup()

from django.utils import timezone
from django.db import transaction

from maintenance.models import (
    MaintenanceTicket,
    MaintenanceTicketUpdate,
)
from organizations.models import Company
from components.models import Component
from raw_materials.models import RawMaterial


COMPANY_ID = 8
INTERVAL_SECONDS = 5 * 60

SITE_LOCATION = "Auto Site - Unit 1"
PRIORITY = MaintenanceTicket.Priority.MEDIUM
MAINTENANCE_TYPE = MaintenanceTicket.MaintenanceType.ONSITE

DESCRIPTION_PREFIX = "Auto-generated ticket for testing"


def get_random_asset():

    components = list(Component.objects.all())
    raw_materials = list(RawMaterial.objects.all())

    available_assets = []

    available_assets.extend(
        [("COMPONENT", component) for component in components]
    )

    available_assets.extend(
        [("RAW_MATERIAL", material) for material in raw_materials]
    )

    if not available_assets:
        raise ValueError(
            "No components or raw materials exist. "
            "Create at least one asset before raising tickets."
        )

    return random.choice(available_assets)


@transaction.atomic
def raise_ticket():

    company = Company.objects.get(pk=COMPANY_ID)
    current_time = timezone.now()

    ticket_type, asset = get_random_asset()

    ticket_data = {
        "company": company,
        "reported_by": company,
        "maintenance_type": MAINTENANCE_TYPE,
        "site_location": SITE_LOCATION,
        "priority": PRIORITY,
        "description": (
            f"{DESCRIPTION_PREFIX}. "
            f"Raised at {current_time.isoformat()}"
        ),
        "status": MaintenanceTicket.Status.RAISED,
        "reported_at": current_time,
    }

    if ticket_type == "COMPONENT":
        ticket_data["component"] = asset
        ticket_data["raw_material"] = None

    else:
        ticket_data["component"] = None
        ticket_data["raw_material"] = asset

    ticket = MaintenanceTicket.objects.create(**ticket_data)

    MaintenanceTicketUpdate.objects.create(
        ticket=ticket,
        event_type=MaintenanceTicketUpdate.EventType.TICKET_RAISED,
        status_at_event=MaintenanceTicket.Status.RAISED,
        title="Ticket created (auto).",
        remarks="Raised by auto_raise_ticket script.",
        performed_by=company,
        event_at=current_time,
    )

    print(
        f"[{timezone.localtime(current_time)}] "
        f"Raised: {ticket.ticket_number} "
        f"| Company: {company.company_name} "
        f"| Company ID: {company.pk} "
        f"| Type: {ticket_type} "
        f"| Asset: {asset} "
        f"| Asset ID: {asset.pk} "
        f"| Ticket ID: {ticket.pk}"
    )

    return ticket


if __name__ == "__main__":

    print(
        f"Auto-raise every {INTERVAL_SECONDS // 60} minutes "
        f"| company_id={COMPANY_ID} "
        f"| asset_type=RANDOM"
    )

    print("Ctrl+C to stop.\n")

    while True:

        try:
            raise_ticket()

        except KeyboardInterrupt:
            print("\nAuto-ticket script stopped.")
            break

        except Exception as e:
            print(
                f"[{timezone.localtime(timezone.now())}] "
                f"Error: {e}"
            )

        try:
            time.sleep(INTERVAL_SECONDS)

        except KeyboardInterrupt:
            print("\nAuto-ticket script stopped.")
            break
