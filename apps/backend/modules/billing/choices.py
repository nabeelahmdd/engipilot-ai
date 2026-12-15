"""Stable billing lifecycle and entitlement types."""

from django.db import models


class PlanVersionStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    RETIRED = "retired", "Retired"


class BillingInterval(models.TextChoices):
    MONTHLY = "monthly", "Monthly"
    YEARLY = "yearly", "Yearly"


class FeatureType(models.TextChoices):
    BOOLEAN = "boolean", "Boolean"
    RESOURCE_LIMIT = "resource_limit", "Resource limit"
    METERED_QUOTA = "metered_quota", "Metered quota"


class ResetInterval(models.TextChoices):
    NONE = "none", "None"
    BILLING_PERIOD = "billing_period", "Billing period"


class SubscriptionStatus(models.TextChoices):
    TRIALING = "trialing", "Trialing"
    ACTIVE = "active", "Active"
    PAST_DUE = "past_due", "Past due"
    CANCELLED = "cancelled", "Cancelled"
    EXPIRED = "expired", "Expired"


class BillingEventStatus(models.TextChoices):
    RECEIVED = "received", "Received"
    PROCESSED = "processed", "Processed"
    FAILED = "failed", "Failed"
    IGNORED = "ignored", "Ignored"


CURRENT_SUBSCRIPTION_STATUSES = (
    SubscriptionStatus.TRIALING,
    SubscriptionStatus.ACTIVE,
    SubscriptionStatus.PAST_DUE,
)
TERMINAL_SUBSCRIPTION_STATUSES = (
    SubscriptionStatus.CANCELLED,
    SubscriptionStatus.EXPIRED,
)
