# utils.py
from datetime import datetime
from django.db import transaction
from .models import SequenceGenerator


def generate_product_uid(company):

    with transaction.atomic():
        sequence, created = SequenceGenerator.objects.select_for_update().get_or_create(
        company=company,
        entity_name="PRODUCT",
        defaults={"next_sequence": 1},
    )
        current_number = sequence.next_sequence
        year = datetime.now().year
        product_uid = (
            f"PROD-{year}-{str(current_number).zfill(8)}"
        )
        sequence.next_sequence += 1
        sequence.save(
            update_fields=["next_sequence"]
        )

    return product_uid


def generate_product_serial_num(company):
    pass