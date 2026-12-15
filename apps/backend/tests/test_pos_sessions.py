from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.sales.models import CashMovement, POSSession
from tests.sales_fixtures import make_sale

pytestmark = pytest.mark.django_db


def test_one_open_session_per_register():
    org, store, _, _, actor, _, register, session, _, _ = make_sale()
    with pytest.raises(IntegrityError), transaction.atomic():
        POSSession.objects.create(
            organization=org,
            store=store,
            register=register,
            cashier=actor,
            currency_code="INR",
            opened_at=timezone.now(),
        )
    session.status = "closed"
    session.closed_at = timezone.now()
    session.closed_by = actor
    session.actual_closing_cash = Decimal(100)
    session.expected_closing_cash = Decimal(100)
    session.full_clean()
    session.save()
    POSSession.objects.create(
        organization=org,
        store=store,
        register=register,
        cashier=actor,
        currency_code="INR",
        opened_at=timezone.now(),
    )


def test_close_requires_reconciliation_fields():
    *_, session, _, _ = make_sale()
    session.status = "closed"
    with pytest.raises(IntegrityError), transaction.atomic():
        session.save()


def test_cash_movement_idempotency_and_amount():
    org, store, _, _, actor, _, _, session, _, _ = make_sale()
    movement = CashMovement.objects.create(
        organization=org,
        store=store,
        session=session,
        currency_code="INR",
        direction="in",
        amount=Decimal(20),
        reason="Change",
        performed_by=actor,
        occurred_at=timezone.now(),
    )
    movement.full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        CashMovement.objects.create(
            organization=org,
            store=store,
            session=session,
            currency_code="INR",
            direction="out",
            amount=Decimal(20),
            reason="Safe",
            performed_by=actor,
            occurred_at=timezone.now(),
            operation_id=movement.operation_id,
        )
    movement.amount = Decimal(0)
    with pytest.raises(IntegrityError), transaction.atomic():
        movement.save()
