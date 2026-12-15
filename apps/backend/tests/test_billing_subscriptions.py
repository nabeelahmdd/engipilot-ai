from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from modules.billing.models import Subscription
from tests.billing_fixtures import make_price, make_subscription
from tests.organization_fixtures import make_org

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("status", ["active", "past_due", "trialing"])
def test_one_current_subscription_per_org(status: str) -> None:
    org = make_org()
    price = make_price()
    make_subscription(org, price).save()
    duplicate = make_subscription(org, price, status=status)
    if status == "trialing":
        duplicate.trial_ends_at = duplicate.current_period_end
    with pytest.raises(IntegrityError), transaction.atomic():
        duplicate.save()
    make_subscription(make_org("other"), price).save()


def test_history_and_scheduled_cancellation() -> None:
    org = make_org()
    price = make_price()
    old = make_subscription(org, price)
    old.cancel_at_period_end = True
    old.full_clean()
    old.save()
    old.status = "cancelled"
    old.cancel_at_period_end = False
    old.cancelled_at = old.started_at + timedelta(days=1)
    old.ended_at = old.cancelled_at
    old.full_clean()
    old.save()
    make_subscription(org, price).save()
    assert Subscription.objects.filter(organization=org).count() == 2
    with pytest.raises(ProtectedError):
        price.delete()


@pytest.mark.parametrize(
    "case",
    [
        "backward_period",
        "missing_trial_end",
        "active_ended",
        "expired_without_end",
        "cancelled_without_cancel_time",
    ],
)
def test_subscription_lifecycle_constraints(case: str) -> None:
    sub = make_subscription(make_org(), make_price())
    if case == "backward_period":
        sub.current_period_end = sub.current_period_start
    elif case == "missing_trial_end":
        sub.status = "trialing"
    elif case == "active_ended":
        sub.ended_at = timezone.now()
    elif case == "expired_without_end":
        sub.status = "expired"
    else:
        sub.status = "cancelled"
        sub.ended_at = timezone.now()
    with pytest.raises(IntegrityError), transaction.atomic():
        sub.save()


def test_provider_reference_is_required_and_unique() -> None:
    price = make_price()
    first = make_subscription(make_org("first"), price, provider="stripe")
    with pytest.raises(IntegrityError), transaction.atomic():
        first.save()
    first.external_subscription_id = "sub_test"
    first.save()
    duplicate = make_subscription(
        make_org("second"),
        price,
        provider="stripe",
        external_subscription_id="sub_test",
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        duplicate.save()
    duplicate.provider = "razorpay"
    duplicate.save()


def test_draft_plan_cannot_be_subscribed_by_validated_write() -> None:
    price = make_price()
    version = price.plan_version
    version.status = "draft"
    version.published_at = None
    version.save()
    with pytest.raises(ValidationError, match="Draft plans"):
        make_subscription(make_org(), price).full_clean()
