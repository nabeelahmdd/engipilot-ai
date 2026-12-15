from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.billing.models import (
    Feature,
    Plan,
    PlanEntitlement,
    PlanPrice,
    PlanVersion,
)
from tests.billing_fixtures import make_price

pytestmark = pytest.mark.django_db


def test_no_commercial_prices_seeded() -> None:
    assert Plan.objects.count() == 0
    assert PlanPrice.objects.count() == 0
    assert Feature.objects.count() == 13


def test_plan_version_and_currency_price_uniqueness() -> None:
    price = make_price()
    version = price.plan_version
    PlanVersion.objects.create(plan=version.plan, version=2)
    PlanPrice.objects.create(
        plan_version=version,
        currency_code="USD",
        amount=Decimal("9.99"),
        billing_interval="monthly",
    )
    PlanPrice.objects.create(
        plan_version=version,
        currency_code="INR",
        amount=Decimal("1000.00"),
        billing_interval="yearly",
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        PlanVersion.objects.create(plan=version.plan, version=1)
    with pytest.raises(IntegrityError), transaction.atomic():
        PlanPrice.objects.create(
            plan_version=version,
            currency_code="INR",
            amount=Decimal("1"),
            billing_interval="monthly",
        )


@pytest.mark.parametrize("version", [0, -1])
def test_invalid_plan_version(version: int) -> None:
    plan = Plan.objects.create(code="test", name="Test")
    with pytest.raises(IntegrityError), transaction.atomic():
        PlanVersion.objects.create(plan=plan, version=version)


def test_publication_requires_timestamp() -> None:
    plan = Plan.objects.create(code="test", name="Test")
    with pytest.raises(IntegrityError), transaction.atomic():
        PlanVersion.objects.create(plan=plan, version=1, status="published")
    with pytest.raises(IntegrityError), transaction.atomic():
        PlanVersion.objects.create(plan=plan, version=1, published_at=timezone.now())


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("amount", Decimal("-0.01")),
        ("currency_code", "inr"),
        ("billing_interval", "weekly"),
    ],
)
def test_price_constraints(field: str, value: object) -> None:
    price = make_price()
    setattr(price, field, value)
    with pytest.raises(IntegrityError), transaction.atomic():
        price.save()


def test_free_price_is_allowed() -> None:
    price = make_price()
    price.amount = Decimal("0")
    price.full_clean()
    price.save()
    assert price.amount == Decimal("0")


@pytest.mark.parametrize("limit", [None, 0, 5])
def test_resource_limit_semantics(limit: int | None) -> None:
    entitlement = PlanEntitlement(
        plan_version=make_price().plan_version,
        feature=Feature.objects.get(code="stores.max_count"),
        limit=limit,
    )
    entitlement.full_clean()
    entitlement.save()
    assert entitlement.limit == limit


def test_entitlement_uniqueness_and_negative_limit() -> None:
    version = make_price().plan_version
    feature = Feature.objects.get(code="stores.max_count")
    PlanEntitlement.objects.create(plan_version=version, feature=feature, limit=5)
    with pytest.raises(IntegrityError), transaction.atomic():
        PlanEntitlement.objects.create(plan_version=version, feature=feature)
    with pytest.raises(IntegrityError), transaction.atomic():
        PlanEntitlement.objects.create(
            plan_version=version,
            feature=Feature.objects.get(code="staff.max_count"),
            limit=-1,
        )


def test_boolean_and_metered_feature_validation() -> None:
    version = make_price().plan_version
    boolean = PlanEntitlement(
        plan_version=version, feature=Feature.objects.get(code="imports.pdf"), limit=1
    )
    with pytest.raises(ValidationError, match="Boolean features"):
        boolean.full_clean()
    boolean.limit = None
    boolean.full_clean()
    metered = PlanEntitlement(
        plan_version=version,
        feature=Feature.objects.get(code="imports.pages"),
        limit=50,
    )
    with pytest.raises(ValidationError, match="Invalid reset"):
        metered.full_clean()
    metered.reset_interval = "billing_period"
    metered.full_clean()
    metered.save()


def test_disabled_entitlement_cannot_have_quota() -> None:
    entitlement = PlanEntitlement(
        plan_version=make_price().plan_version,
        feature=Feature.objects.get(code="ai.credits"),
        is_enabled=False,
        limit=10,
        reset_interval="billing_period",
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        entitlement.save()
