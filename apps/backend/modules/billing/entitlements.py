"""Read-only entitlement decisions; mutation services own quota locking."""

from dataclasses import dataclass
from datetime import datetime

from django.core.exceptions import PermissionDenied
from django.utils import timezone

from modules.billing.choices import (
    FeatureType,
    PlanVersionStatus,
    ResetInterval,
    SubscriptionStatus,
)
from modules.billing.models import PlanEntitlement
from modules.organizations.choices import OrganizationStatus


class EntitlementDenied(PermissionDenied):
    """An active subscription does not grant the requested feature."""


@dataclass(frozen=True, slots=True)
class Entitlement:
    subscription_id: int
    feature_code: str
    feature_type: str
    limit: int | None


def require_entitlement(
    *,
    organization_id: int,
    feature_code: str,
    expected_type: FeatureType,
    at: datetime | None = None,
) -> Entitlement:
    """Evaluate current subscription eligibility; missing and disabled deny."""
    instant = at if at is not None else timezone.now()
    if timezone.is_naive(instant):
        raise ValueError("Entitlement timestamp must be timezone aware.")
    # A retired price/version does not invalidate an existing subscription.
    # A past-due subscription has no grace period until policy is implemented.
    from modules.billing.models import Subscription

    subscription = (
        Subscription.objects.select_related("plan_price__plan_version")
        .filter(
            organization_id=organization_id,
            organization__archived_at__isnull=True,
            organization__status=OrganizationStatus.ACTIVE,
            status__in=[SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING],
            started_at__lte=instant,
            current_period_start__lte=instant,
            current_period_end__gt=instant,
            plan_price__plan_version__status__in=[
                PlanVersionStatus.PUBLISHED,
                PlanVersionStatus.RETIRED,
            ],
        )
        .first()
    )
    if subscription is None:
        raise EntitlementDenied("No eligible subscription.")
    if subscription.status == SubscriptionStatus.TRIALING and (
        subscription.trial_ends_at is None or subscription.trial_ends_at <= instant
    ):
        raise EntitlementDenied("Trial has ended.")

    entitlement = (
        PlanEntitlement.objects.select_related("feature")
        .filter(
            plan_version_id=subscription.plan_price.plan_version_id,
            feature__code=feature_code,
            feature__feature_type=expected_type,
            is_enabled=True,
        )
        .first()
    )
    if entitlement is None:
        raise EntitlementDenied("Feature not enabled.")
    expected_reset = (
        ResetInterval.BILLING_PERIOD
        if expected_type == FeatureType.METERED_QUOTA
        else ResetInterval.NONE
    )
    if entitlement.reset_interval != expected_reset or (
        expected_type == FeatureType.BOOLEAN and entitlement.limit is not None
    ):
        raise EntitlementDenied("Invalid entitlement configuration.")
    return Entitlement(
        subscription_id=subscription.pk,
        feature_code=feature_code,
        feature_type=expected_type,
        limit=entitlement.limit,
    )


def require_capacity(
    entitlement: Entitlement, *, current: int, requested: int = 1
) -> None:
    """Check a caller-supplied count; caller must lock the authoritative resource."""
    if entitlement.feature_type not in (
        FeatureType.RESOURCE_LIMIT,
        FeatureType.METERED_QUOTA,
    ):
        raise ValueError("Feature is not a capacity entitlement.")
    if current < 0 or requested < 1:
        raise ValueError("Invalid capacity request.")
    if entitlement.limit is not None and current + requested > entitlement.limit:
        raise EntitlementDenied("Feature capacity exceeded.")
