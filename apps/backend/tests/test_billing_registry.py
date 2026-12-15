from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from modules.billing.models import BillingCustomer, BillingEvent, Feature
from modules.organizations.models import Permission, RolePermission
from tests.organization_fixtures import make_org

pytestmark = pytest.mark.django_db


def test_billing_permissions_are_scoped_to_owner_and_admin() -> None:
    grants = RolePermission.objects.filter(
        permission__code__startswith="billing."
    ).values_list("role__code", "permission__code")
    assert set(grants) == {
        ("OWNER", "billing.read"),
        ("OWNER", "billing.manage"),
        ("ORG_ADMIN", "billing.read"),
    }


def test_registry_seed_is_idempotent() -> None:
    migration = import_module("modules.billing.migrations.0003_seed_billing_registry")
    counts = (
        Feature.objects.count(),
        Permission.objects.count(),
        RolePermission.objects.count(),
    )
    with connection.schema_editor(atomic=False) as editor:
        migration.seed_registry(apps, editor)
        migration.seed_registry(apps, editor)
    assert counts == (
        Feature.objects.count(),
        Permission.objects.count(),
        RolePermission.objects.count(),
    )


def test_provider_customer_uniqueness() -> None:
    org = make_org()
    BillingCustomer.objects.create(
        organization=org, provider="stripe", external_customer_id="cus_test"
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        BillingCustomer.objects.create(
            organization=org, provider="stripe", external_customer_id="cus_other"
        )
    other = make_org("other")
    with pytest.raises(IntegrityError), transaction.atomic():
        BillingCustomer.objects.create(
            organization=other, provider="stripe", external_customer_id="cus_test"
        )
    BillingCustomer.objects.create(
        organization=other, provider="razorpay", external_customer_id="cus_test"
    )


def test_provider_event_deduplication_and_state() -> None:
    event = BillingEvent.objects.create(
        provider="stripe",
        external_event_id="evt_test",
        event_type="subscription.updated",
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        BillingEvent.objects.create(
            provider="stripe", external_event_id="evt_test", event_type="duplicate"
        )
    BillingEvent.objects.create(
        provider="razorpay",
        external_event_id="evt_test",
        event_type="subscription.updated",
    )
    event.status = "processed"
    with pytest.raises(IntegrityError), transaction.atomic():
        event.save()
    event.processed_at = timezone.now()
    event.full_clean()
    event.save()
