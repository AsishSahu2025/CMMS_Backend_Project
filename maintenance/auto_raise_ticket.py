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

from django.db import transaction
from django.utils import timezone

from maintenance.models import MaintenanceTicket, MaintenanceTicketUpdate
from organizations.models import Company
from components.models import Component, ComponentSerial
from raw_materials.models import RawMaterial, RawMaterialUnit


COMPANY_ID = 8
INTERVAL_SECONDS = 5 * 60

SITE_LOCATION = "Auto Site - Unit 1"
PRIORITY = MaintenanceTicket.Priority.MEDIUM
MAINTENANCE_TYPE = MaintenanceTicket.MaintenanceType.ONSITE

DESCRIPTION_PREFIX = "Auto-generated ticket for testing"


def get_random_asset(company):
    """
    Select an active component that has an ISSUED serial, or an active
    raw material that has an AVAILABLE unit.
    """
    available_assets = []

    components = Component.objects.filter(
        company=company,
        is_active=True,
    )

    for component in components:
        has_issued_serial = ComponentSerial.objects.filter(
            company=company,
            component=component,
            status=ComponentSerial.Status.ISSUED,
            is_active=True,
        ).exists()

        if has_issued_serial:
            available_assets.append(("COMPONENT", component))

    raw_materials = RawMaterial.objects.filter(
        company=company,
        is_active=True,
    )

    for material in raw_materials:
        has_available_unit = RawMaterialUnit.objects.filter(
            raw_material=material,
            raw_material__company=company,
            status=RawMaterialUnit.Status.AVAILABLE,
        ).exists()

        if has_available_unit:
            available_assets.append(("RAW_MATERIAL", material))

    if not available_assets:
        raise ValueError(
            "No eligible asset found. At least one active component must have "
            "an ISSUED serial, or one active raw material must have an "
            "AVAILABLE unit."
        )

    return random.choice(available_assets)


def pick_component_serial(company, component):
    return (
        ComponentSerial.objects.filter(
            company=company,
            component=component,
            status=ComponentSerial.Status.ISSUED,
            is_active=True,
        )
        .order_by("created_at", "id")
        .first()
    )


def pick_raw_unit(company, material):
    return (
        RawMaterialUnit.objects.filter(
            raw_material=material,
            raw_material__company=company,
            status=RawMaterialUnit.Status.AVAILABLE,
        )
        .select_related("receipt")
        .order_by("created_at", "id")
        .first()
    )


@transaction.atomic
def raise_ticket():
    company = Company.objects.get(pk=COMPANY_ID)
    current_time = timezone.now()

    ticket_type, asset = get_random_asset(company)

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
        "component": None,
        "raw_material": None,
        "serial_number": None,
        "batch_number": None,
    }

    if ticket_type == "COMPONENT":
        serial = pick_component_serial(company, asset)

        if serial is None:
            raise ValueError(
                f"No ISSUED serial found for component "
                f"id={asset.pk} ({asset.component_code})."
            )

        ticket_data["component"] = asset
        ticket_data["serial_number"] = serial.serial_number
        ticket_data["batch_number"] = serial.batch_number

        asset_label = f"{asset.component_code} / {serial.serial_number}"

    else:
        unit = pick_raw_unit(company, asset)

        if unit is None:
            raise ValueError(
                f"No AVAILABLE unit found for raw material id={asset.pk}."
            )

        ticket_data["raw_material"] = asset
        ticket_data["serial_number"] = unit.unit_code
        ticket_data["batch_number"] = (
            unit.receipt.batch_number if unit.receipt_id else None
        )

        asset_label = f"{asset.code} / {unit.unit_code}"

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

    company_name = getattr(company, "company_name", None) or str(company)

    print(
        f"[{timezone.localtime(current_time)}] "
        f"Raised: {ticket.ticket_number} "
        f"| Company: {company_name} "
        f"| Company ID: {company.pk} "
        f"| Type: {ticket_type} "
        f"| Asset: {asset_label} "
        f"| Asset ID: {asset.pk} "
        f"| Serial: {ticket.serial_number} "
        f"| Ticket ID: {ticket.pk}",
        flush=True,
    )

    return ticket


def main():
    print(
        f"Auto-raise every {INTERVAL_SECONDS // 60} minutes "
        f"| company_id={COMPANY_ID} "
        f"| component=ISSUED serial "
        f"| raw_material=AVAILABLE unit",
        flush=True,
    )
    print("Press Ctrl+C to stop.\n", flush=True)

    while True:
        try:
            raise_ticket()
        except KeyboardInterrupt:
            print("\nAuto-ticket script stopped.", flush=True)
            break
        except Exception as exc:
            print(
                f"[{timezone.localtime(timezone.now())}] Error: {exc}",
                flush=True,
            )

        try:
            time.sleep(INTERVAL_SECONDS)
        except KeyboardInterrupt:
            print("\nAuto-ticket script stopped.", flush=True)
            break


if __name__ == "__main__":
    main()
