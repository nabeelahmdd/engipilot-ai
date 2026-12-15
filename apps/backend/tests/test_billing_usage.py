from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.billing.models import Feature, UsageCounter
from tests.billing_fixtures import make_price, make_subscription
from tests.organization_fixtures import make_org

pytestmark = pytest.mark.django_db


def make_counter() -> UsageCounter:
    org = make_org()
    sub = make_subscription(org, make_price())
    sub.save()
    return UsageCounter(
        organization=org,
        subscription=sub,
        feature=Feature.objects.get(code="imports.pages"),
        period_start=sub.current_period_start,
        period_end=sub.current_period_end,
    )


def test_cross_tenant_usage_rejected_even_in_bulk_write() -> None:
    counter = make_counter()
    counter.organization = make_org("other")
    with pytest.raises(ValidationError, match="tenant mismatch"):
        counter.full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        UsageCounter.objects.bulk_create([counter])


def test_usage_period_uniqueness() -> None:
    counter = make_counter()
    counter.full_clean()
    counter.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        UsageCounter.objects.create(
            organization=counter.organization,
            subscription=counter.subscription,
            feature=counter.feature,
            period_start=counter.period_start,
            period_end=counter.period_end + timedelta(days=1),
        )


@pytest.mark.parametrize("case", ["negative", "backward"])
def test_usage_constraints(case: str) -> None:
    counter = make_counter()
    if case == "negative":
        counter.used_quantity = -1
    else:
        counter.period_end = counter.period_start
    with pytest.raises(IntegrityError), transaction.atomic():
        counter.save()


def test_only_metered_features_use_counters() -> None:
    counter = make_counter()
    counter.feature = Feature.objects.get(code="stores.max_count")
    with pytest.raises(ValidationError, match="Only metered"):
        counter.full_clean()
