"""Unpublished test-only pricing and subscription fixtures."""

from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from modules.billing.models import Plan, PlanPrice, PlanVersion, Subscription
from modules.organizations.models import Organization


def make_price() -> PlanPrice:
    plan = Plan.objects.create(code="test_plan", name="Test plan")
    version = PlanVersion.objects.create(
        plan=plan, version=1, status="published", published_at=timezone.now()
    )
    return PlanPrice.objects.create(
        plan_version=version,
        currency_code="INR",
        amount=Decimal("100.0000"),
        billing_interval="monthly",
    )


def make_subscription(
    organization: Organization, price: PlanPrice, **overrides
) -> Subscription:
    now = timezone.now()
    values = {
        "organization": organization,
        "plan_price": price,
        "status": "active",
        "started_at": now,
        "current_period_start": now,
        "current_period_end": now + timedelta(days=30),
    }
    values.update(overrides)
    return Subscription(**values)
