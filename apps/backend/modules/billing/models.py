"""Versioned commercial configuration, subscriptions and usage schema."""

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Trim

from modules.billing.choices import (
    CURRENT_SUBSCRIPTION_STATUSES,
    TERMINAL_SUBSCRIPTION_STATUSES,
    BillingEventStatus,
    BillingInterval,
    FeatureType,
    PlanVersionStatus,
    ResetInterval,
    SubscriptionStatus,
)
from modules.core.models import AuditedModel, BaseModel


class Plan(AuditedModel):
    name = models.CharField(max_length=120)
    code = models.CharField(
        max_length=64, validators=[RegexValidator(r"^[a-z][a-z0-9_]*$")], unique=True
    )
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    is_public = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[a-z][a-z0-9_]*$"),
                name="bill_plan_code_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.code


class PlanVersion(AuditedModel):
    plan = models.ForeignKey(
        "Plan",
        on_delete=models.PROTECT,
        related_name="versions",
    )
    version = models.PositiveIntegerField()
    status = models.CharField(
        max_length=16,
        choices=PlanVersionStatus.choices,
        default=PlanVersionStatus.DRAFT,
    )
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plan", "version"],
                name="bill_plan_version_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(version__gte=1),
                name="bill_plan_version_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=PlanVersionStatus.values),
                name="bill_plan_version_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=PlanVersionStatus.DRAFT, published_at__isnull=True)
                    | (
                        models.Q(
                            status__in=[
                                PlanVersionStatus.PUBLISHED,
                                PlanVersionStatus.RETIRED,
                            ]
                        )
                        & models.Q(published_at__isnull=False)
                    )
                ),
                name="bill_plan_publication_state",
            ),
        ]


class PlanPrice(AuditedModel):
    plan_version = models.ForeignKey(
        "PlanVersion",
        on_delete=models.PROTECT,
        related_name="prices",
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    billing_interval = models.CharField(max_length=16, choices=BillingInterval.choices)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plan_version", "currency_code", "billing_interval"],
                name="bill_plan_price_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gte=0),
                name="bill_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="bill_price_currency_shape",
            ),
            models.CheckConstraint(
                condition=models.Q(billing_interval__in=BillingInterval.values),
                name="bill_price_interval_valid",
            ),
        ]


class Feature(BaseModel):
    name = models.CharField(max_length=120)
    code = models.CharField(
        max_length=100,
        validators=[RegexValidator(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")],
        unique=True,
    )
    description = models.TextField(blank=True, default="")
    feature_type = models.CharField(max_length=16, choices=FeatureType.choices)
    unit = models.CharField(max_length=32, blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    code__regex=r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$"
                ),
                name="bill_feature_code_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(feature_type__in=FeatureType.values),
                name="bill_feature_type_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(feature_type=FeatureType.BOOLEAN, unit="")
                    | (~models.Q(feature_type=FeatureType.BOOLEAN) & ~models.Q(unit=""))
                ),
                name="bill_feature_unit_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.code


class PlanEntitlement(AuditedModel):
    plan_version = models.ForeignKey(
        "PlanVersion",
        on_delete=models.PROTECT,
        related_name="entitlements",
    )
    feature = models.ForeignKey(
        "Feature",
        on_delete=models.PROTECT,
        related_name="plan_entitlements",
    )
    is_enabled = models.BooleanField(default=True)
    limit = models.PositiveBigIntegerField(null=True, blank=True)
    reset_interval = models.CharField(
        max_length=16, choices=ResetInterval.choices, default=ResetInterval.NONE
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plan_version", "feature"],
                name="bill_entitlement_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(limit__isnull=True) | models.Q(limit__gte=0),
                name="bill_entitlement_limit_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(reset_interval__in=ResetInterval.values),
                name="bill_entitlement_reset_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(is_enabled=True)
                | models.Q(limit__isnull=True, reset_interval=ResetInterval.NONE),
                name="bill_disabled_entitlement_empty",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.feature_id or not self.is_enabled:
            return
        kind = (
            Feature.objects.filter(pk=self.feature_id)
            .values_list("feature_type", flat=True)
            .first()
        )
        if kind == FeatureType.BOOLEAN and self.limit is not None:
            raise ValidationError({"limit": "Boolean features cannot have quotas."})
        expected = (
            ResetInterval.BILLING_PERIOD
            if kind == FeatureType.METERED_QUOTA
            else ResetInterval.NONE
        )
        if self.reset_interval != expected:
            raise ValidationError({"reset_interval": "Invalid reset for feature type."})


class Subscription(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    plan_price = models.ForeignKey(
        "PlanPrice",
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    status = models.CharField(max_length=16, choices=SubscriptionStatus.choices)
    started_at = models.DateTimeField()
    trial_ends_at = models.DateTimeField(null=True, blank=True)
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField()
    cancel_at_period_end = models.BooleanField(default=False)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    provider = models.CharField(
        max_length=32,
        validators=[RegexValidator(r"^[a-z][a-z0-9_]*$")],
        default="internal",
    )
    external_subscription_id = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=SubscriptionStatus.values),
                name="bill_subscription_status_valid",
            ),
            models.UniqueConstraint(
                fields=["organization"],
                condition=models.Q(status__in=CURRENT_SUBSCRIPTION_STATUSES),
                name="bill_one_current_subscription",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"],
                name="bill_subscription_id_tenant_unique",
            ),
            models.UniqueConstraint(
                fields=["provider", "external_subscription_id"],
                condition=models.Q(external_subscription_id__isnull=False),
                name="bill_external_subscription_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    current_period_end__gt=models.F("current_period_start"),
                    current_period_start__gte=models.F("started_at"),
                ),
                name="bill_subscription_period_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(trial_ends_at__isnull=True)
                    | models.Q(trial_ends_at__gt=models.F("started_at"))
                )
                & (
                    ~models.Q(status=SubscriptionStatus.TRIALING)
                    | models.Q(trial_ends_at__isnull=False)
                ),
                name="bill_subscription_trial_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status__in=CURRENT_SUBSCRIPTION_STATUSES, ended_at__isnull=True
                    )
                    | models.Q(
                        status__in=TERMINAL_SUBSCRIPTION_STATUSES,
                        ended_at__isnull=False,
                        cancel_at_period_end=False,
                        ended_at__gte=models.F("started_at"),
                    )
                ),
                name="bill_subscription_end_state",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status=SubscriptionStatus.CANCELLED,
                        cancelled_at__isnull=False,
                        cancelled_at__gte=models.F("started_at"),
                        ended_at__gte=models.F("cancelled_at"),
                    )
                    | (
                        ~models.Q(status=SubscriptionStatus.CANCELLED)
                        & models.Q(cancelled_at__isnull=True)
                    )
                ),
                name="bill_subscription_cancel_state",
            ),
            models.CheckConstraint(
                condition=models.Q(provider__regex=r"^[a-z][a-z0-9_]*$"),
                name="bill_subscription_provider_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(provider="internal", external_subscription_id__isnull=True)
                    | (
                        ~models.Q(provider="internal")
                        & models.Q(external_subscription_id__isnull=False)
                        & ~models.Q(external_subscription_id="")
                        & models.Q(
                            external_subscription_id=Trim("external_subscription_id")
                        )
                    )
                ),
                name="bill_subscription_provider_pair",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.plan_price_id and self.status in CURRENT_SUBSCRIPTION_STATUSES:
            if PlanPrice.objects.filter(
                pk=self.plan_price_id, plan_version__status=PlanVersionStatus.DRAFT
            ).exists():
                raise ValidationError(
                    {"plan_price": "Draft plans cannot be subscribed."}
                )


class BillingCustomer(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="billing_customers",
    )
    provider = models.CharField(
        max_length=32, validators=[RegexValidator(r"^[a-z][a-z0-9_]*$")]
    )
    external_customer_id = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "provider"],
                name="bill_org_provider_customer_unique",
            ),
            models.UniqueConstraint(
                fields=["provider", "external_customer_id"],
                name="bill_external_customer_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(provider__regex=r"^[a-z][a-z0-9_]*$")
                & ~models.Q(provider="internal"),
                name="bill_customer_provider_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(external_customer_id="")
                & models.Q(external_customer_id=Trim("external_customer_id")),
                name="bill_customer_external_id_valid",
            ),
        ]


class BillingEvent(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="billing_events",
        null=True,
        blank=True,
    )
    provider = models.CharField(
        max_length=32, validators=[RegexValidator(r"^[a-z][a-z0-9_]*$")]
    )
    external_event_id = models.CharField(max_length=255)
    event_type = models.CharField(max_length=128)
    status = models.CharField(
        max_length=16,
        choices=BillingEventStatus.choices,
        default=BillingEventStatus.RECEIVED,
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)
    error_code = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "external_event_id"],
                name="bill_provider_event_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(provider__regex=r"^[a-z][a-z0-9_]*$")
                & ~models.Q(provider="internal"),
                name="bill_event_provider_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(external_event_id="")
                & models.Q(external_event_id=Trim("external_event_id")),
                name="bill_event_external_id_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(event_type=""),
                name="bill_event_type_present",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=BillingEventStatus.values),
                name="bill_event_status_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status__in=[
                            BillingEventStatus.PROCESSED,
                            BillingEventStatus.IGNORED,
                        ],
                        processed_at__isnull=False,
                    )
                    | (
                        models.Q(
                            status__in=[
                                BillingEventStatus.RECEIVED,
                                BillingEventStatus.FAILED,
                            ],
                            processed_at__isnull=True,
                        )
                    )
                ),
                name="bill_event_processed_state",
            ),
        ]


class UsageCounter(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="usage_counters",
    )
    subscription = models.ForeignKey(
        "Subscription",
        on_delete=models.PROTECT,
        related_name="usage_counters",
    )
    feature = models.ForeignKey(
        "Feature",
        on_delete=models.PROTECT,
        related_name="usage_counters",
    )
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    used_quantity = models.PositiveBigIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["subscription", "feature", "period_start"],
                name="bill_usage_period_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(period_end__gt=models.F("period_start")),
                name="bill_usage_period_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(used_quantity__gte=0),
                name="bill_usage_nonnegative",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.subscription_id
            and not Subscription.objects.filter(
                pk=self.subscription_id, organization_id=self.organization_id
            ).exists()
        ):
            raise ValidationError({"subscription": "Subscription tenant mismatch."})
        if (
            self.feature_id
            and not Feature.objects.filter(
                pk=self.feature_id, feature_type=FeatureType.METERED_QUOTA
            ).exists()
        ):
            raise ValidationError(
                {"feature": "Only metered features can have counters."}
            )
