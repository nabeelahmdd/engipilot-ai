from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from importlib import import_module

import pytest
from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction

from modules.accounts.models import User
from modules.analytics.models import (
    AnalyticsRuleConfig,
    DailySkuMetric,
    DailyStoreMetric,
    DailySupplierMetric,
    InsightSnapshot,
)
from modules.organizations.models import RolePermission
from tests.inventory_fixtures import make_inventory
from tests.organization_fixtures import make_org, make_store
from tests.purchase_fixtures import make_purchase

pytestmark = pytest.mark.django_db


def daily_fields():
    start = datetime(2026, 12, 1, tzinfo=UTC)
    end = start + timedelta(days=1)
    return dict(
        business_date=date(2026, 12, 1),
        timezone_name="UTC",
        period_start=start,
        period_end=end,
        source_cutoff=end,
        computed_at=end,
        currency_code="INR",
    )


def test_store_metrics_allow_returns_from_prior_sales():
    org = make_org()
    store = make_store(org)
    metric = DailyStoreMetric.objects.create(
        organization=org,
        store=store,
        **daily_fields(),
        gross_sales=Decimal(100),
        discount_total=Decimal(10),
        return_net_revenue=Decimal(150),
        cost_of_goods_sold=Decimal(40),
        recovered_cost=Decimal(80),
    )
    metric.full_clean()
    assert metric.net_revenue == Decimal(-60)
    assert metric.gross_profit == Decimal(-20)
    with pytest.raises(IntegrityError), transaction.atomic():
        DailyStoreMetric.objects.create(organization=org, store=store, **daily_fields())


@pytest.mark.parametrize(
    "field,value",
    [
        ("gross_sales", Decimal(-1)),
        ("discount_total", Decimal(101)),
        ("currency_code", "inr"),
        ("calculation_version", 0),
    ],
)
def test_store_metric_constraints(field, value):
    org = make_org()
    metric = DailyStoreMetric.objects.create(
        organization=org,
        store=make_store(org),
        **daily_fields(),
        gross_sales=Decimal(100),
    )
    setattr(metric, field, value)
    with pytest.raises(IntegrityError), transaction.atomic():
        metric.save()


def test_unknown_inventory_is_not_zero_stock():
    org, store, _, variant = make_inventory()
    metric = DailySkuMetric.objects.create(
        organization=org,
        store=store,
        variant=variant,
        base_unit=variant.base_unit,
        **daily_fields(),
    )
    metric.full_clean()
    assert metric.closing_on_hand is None
    metric.closing_on_hand = Decimal(0)
    with pytest.raises(IntegrityError), transaction.atomic():
        metric.save()
    metric.inventory_snapshot_available = True
    metric.closing_reserved = Decimal(0)
    metric.closing_sellable = Decimal(0)
    metric.closing_inventory_value = Decimal(0)
    metric.expired_quantity = Decimal(0)
    metric.expiring_quantity = Decimal(0)
    metric.full_clean()
    metric.save()
    assert metric.closing_on_hand == 0


def test_sku_inventory_bounds():
    org, store, _, variant = make_inventory()
    metric = DailySkuMetric.objects.create(
        organization=org,
        store=store,
        variant=variant,
        base_unit=variant.base_unit,
        **daily_fields(),
        inventory_snapshot_available=True,
        closing_on_hand=10,
        closing_reserved=2,
        closing_sellable=8,
        closing_inventory_value=50,
        expired_quantity=1,
        expiring_quantity=1,
    )
    metric.closing_sellable = 9
    with pytest.raises(IntegrityError), transaction.atomic():
        metric.save()
    metric.closing_sellable = 8
    metric.expired_quantity = 10
    with pytest.raises(IntegrityError), transaction.atomic():
        metric.save()


def test_supplier_due_cohort_and_line_counts():
    org, store, _, _, _, supplier, _, _ = make_purchase()
    metric = DailySupplierMetric.objects.create(
        organization=org,
        store=store,
        supplier=supplier,
        **daily_fields(),
        due_order_count=3,
        on_time_order_count=2,
        late_order_count=1,
        received_line_count=5,
        rejected_line_count=1,
    )
    metric.full_clean()
    metric.on_time_order_count = 3
    with pytest.raises(IntegrityError), transaction.atomic():
        metric.save()


def test_rule_versions_and_org_default_uniqueness():
    org = make_org()
    rule = AnalyticsRuleConfig.objects.create(organization=org)
    rule.full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        AnalyticsRuleConfig.objects.create(organization=org, version=2)
    rule.is_active = False
    rule.save()
    new = AnalyticsRuleConfig.objects.create(organization=org, version=2)
    new.dead_after_days = 20
    with pytest.raises(IntegrityError), transaction.atomic():
        new.save()
    AnalyticsRuleConfig.objects.create(organization=org, store=make_store(org))


def test_insight_subject_resolution_and_json_shape():
    org, store, _, variant = make_inventory()
    rule = AnalyticsRuleConfig.objects.create(organization=org)
    insight = InsightSnapshot.objects.create(
        organization=org,
        store=store,
        variant=variant,
        rule_config=rule,
        kind="replenishment",
        as_of_date=date(2026, 12, 1),
        computed_at=daily_fields()["computed_at"],
        dedupe_key="a" * 64,
        title="Reorder",
        suggested_quantity=10,
        evidence={"available": "0"},
    )
    insight.full_clean()
    insight.evidence = []
    with pytest.raises(IntegrityError), transaction.atomic():
        insight.save()
    insight.evidence = {}
    insight.status = "resolved"
    with pytest.raises(IntegrityError), transaction.atomic():
        insight.save()
    insight.resolved_by = User.objects.create_user("manager@example.com")
    insight.resolved_at = insight.computed_at
    insight.full_clean()
    insight.save()


def test_rule_store_scope():
    org, store, _, variant = make_inventory()
    other = make_store(org, "OTHER")
    rule = AnalyticsRuleConfig.objects.create(organization=org, store=other)
    insight = InsightSnapshot(
        organization=org,
        store=store,
        variant=variant,
        rule_config=rule,
        kind="stockout",
        as_of_date=date(2026, 12, 1),
        computed_at=daily_fields()["computed_at"],
        dedupe_key="a" * 64,
        title="Stockout",
    )
    with pytest.raises(ValidationError, match="Rule must belong"):
        insight.full_clean()


def test_metric_cross_tenant_store_and_variant():
    org, store, _, variant = make_inventory("first")
    other, other_store, _, other_variant = make_inventory("second")
    with pytest.raises(IntegrityError), transaction.atomic():
        DailyStoreMetric.objects.create(
            organization=org, store=other_store, **daily_fields()
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        DailySkuMetric.objects.create(
            organization=org,
            store=store,
            variant=other_variant,
            base_unit=variant.base_unit,
            **daily_fields(),
        )
    assert other.pk != org.pk


def test_analytics_permissions_seed():
    assert RolePermission.objects.filter(
        role__code="OWNER", permission__code="analytics.cost_read"
    ).exists()
    assert not RolePermission.objects.filter(
        role__scope="store", permission__code="analytics.cost_read"
    ).exists()
    migration = import_module(
        "modules.analytics.migrations.0003_seed_analytics_permissions"
    )
    count = RolePermission.objects.count()
    with connection.schema_editor(atomic=False) as editor:
        migration.seed_permissions(apps, editor)
        migration.seed_permissions(apps, editor)
    assert RolePermission.objects.count() == count
