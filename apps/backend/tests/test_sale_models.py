from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.catalog.models import ProductPackaging
from modules.inventory.models import InventoryBalance, StockMovement
from modules.sales.models import Sale
from tests.sales_fixtures import make_sale

pytestmark = pytest.mark.django_db


def test_draft_sale_does_not_change_inventory():
    *_, sale, line = make_sale()
    sale.full_clean()
    line.full_clean()
    assert sale.status == "draft"
    assert not InventoryBalance.objects.filter(variant=line.variant).exists()
    assert not StockMovement.objects.filter(variant=line.variant).exists()


def test_completed_sale_invoice_state_and_unique_number():
    org, store, _, _, actor, _, _, session, sale, _ = make_sale()
    sale.status = "completed"
    with pytest.raises(IntegrityError), transaction.atomic():
        sale.save()
    sale.completed_at = timezone.now()
    sale.invoice_number = "INV-001"
    sale.full_clean()
    sale.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        Sale.objects.create(
            organization=org,
            store=store,
            pos_session=session,
            cashier=actor,
            reference_number="SALE-002",
            currency_code="INR",
            status="completed",
            invoice_number=sale.invoice_number,
            completed_at=timezone.now(),
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("quantity", Decimal(0)),
        ("base_quantity", Decimal(9)),
        ("conversion_factor", Decimal(0)),
        ("unit_price", Decimal(-1)),
        ("tax_rate", Decimal(101)),
        ("cost_total_snapshot", Decimal(-1)),
    ],
)
def test_sale_line_constraints(field, value):
    *_, line = make_sale()
    setattr(line, field, value)
    with pytest.raises(IntegrityError), transaction.atomic():
        line.save()


def test_packaging_conversion_snapshot():
    org, _, _, variant, *_, line = make_sale()
    package = ProductPackaging.objects.create(
        organization=org,
        variant=variant,
        name="Box",
        code="BOX",
        conversion_factor=Decimal(24),
    )
    line.packaging = package
    line.quantity = Decimal(2)
    line.conversion_factor = Decimal(24)
    line.base_quantity = Decimal(48)
    line.full_clean()
    line.save()
    package.conversion_factor = Decimal(12)
    package.save()
    line.refresh_from_db()
    assert line.base_quantity == 48


def test_sale_total_and_channel_constraints():
    *_, sale, _ = make_sale()
    sale.grand_total = Decimal(99)
    with pytest.raises(IntegrityError), transaction.atomic():
        sale.save()
    sale.grand_total = Decimal(100)
    sale.pos_session = None
    with pytest.raises(IntegrityError), transaction.atomic():
        sale.save()
    sale.channel = "manual"
    sale.full_clean()


def test_currency_matches_organization():
    *_, sale, _ = make_sale()
    sale.currency_code = "USD"
    with pytest.raises(ValidationError, match="valuation currency"):
        sale.full_clean()
