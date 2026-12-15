from datetime import timedelta
from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from modules.accounts.models import User
from modules.billing.choices import FeatureType
from modules.billing.entitlements import (
    EntitlementDenied,
    require_capacity,
    require_entitlement,
)
from modules.billing.models import Feature, PlanEntitlement
from modules.organizations.access import ScopeNotFound, authorize
from modules.organizations.models import Role, StoreMembership
from tests.billing_fixtures import make_price, make_subscription
from tests.organization_fixtures import make_member, make_org, make_store

pytestmark = pytest.mark.django_db


def test_owner_has_store_permission_but_no_unknown_permission():
    org = make_org()
    store = make_store(org)
    actor = User.objects.create_user("owner@example.com")
    make_member(org, actor, "OWNER")
    scope = authorize(
        actor=actor,
        organization_uuid=org.uuid,
        store_uuid=store.uuid,
        permission="sale.complete",
    )
    assert scope.store_id == store.pk
    assert scope.organization_id == org.pk
    with pytest.raises(PermissionDenied):
        authorize(actor=actor, organization_uuid=org.uuid, permission="unknown.write")


def test_store_membership_does_not_grant_org_scope():
    org = make_org()
    store = make_store(org)
    other = make_store(org, "OTHER")
    actor = User.objects.create_user("cashier@example.com")
    member = make_member(org, actor)
    StoreMembership.objects.create(
        organization=org,
        organization_membership=member,
        store=store,
        role=Role.objects.get(code="CASHIER"),
    )
    assert (
        authorize(
            actor=actor,
            organization_uuid=org.uuid,
            store_uuid=store.uuid,
            permission="sale.complete",
        ).store_id
        == store.pk
    )
    with pytest.raises(PermissionDenied):
        authorize(actor=actor, organization_uuid=org.uuid, permission="sale.complete")
    with pytest.raises(ScopeNotFound):
        authorize(
            actor=actor,
            organization_uuid=org.uuid,
            store_uuid=other.uuid,
            permission="sale.complete",
        )
    with pytest.raises(PermissionDenied):
        authorize(
            actor=actor,
            organization_uuid=org.uuid,
            store_uuid=store.uuid,
            permission="sale.cost_read",
        )


def test_revocation_and_inactive_user_are_rechecked():
    org = make_org()
    actor = User.objects.create_user("owner@example.com")
    membership = make_member(org, actor, "OWNER")
    authorize(actor=actor, organization_uuid=org.uuid, permission="organization.read")
    membership.status = "revoked"
    membership.revoked_at = timezone.now()
    membership.save()
    with pytest.raises(ScopeNotFound):
        authorize(
            actor=actor, organization_uuid=org.uuid, permission="organization.read"
        )
    User.objects.filter(pk=actor.pk).update(is_active=False)
    with pytest.raises(PermissionDenied):
        authorize(
            actor=actor, organization_uuid=org.uuid, permission="organization.read"
        )


def test_cross_tenant_and_superuser_do_not_bypass_membership():
    org = make_org()
    other = make_org("other")
    actor = User.objects.create_superuser("admin@example.com", "test-password")
    make_member(org, actor, "OWNER")
    with pytest.raises(ScopeNotFound):
        authorize(
            actor=actor, organization_uuid=other.uuid, permission="organization.read"
        )
    with pytest.raises(ScopeNotFound):
        authorize(
            actor=actor,
            organization_uuid=org.uuid,
            store_uuid=make_store(other).uuid,
            permission="store.read",
        )
    with pytest.raises(ScopeNotFound):
        authorize(actor=actor, organization_uuid=uuid4(), permission="store.read")


def test_entitlement_missing_disabled_and_enabled():
    org = make_org()
    price = make_price()
    sub = make_subscription(org, price)
    sub.save()
    kwargs = dict(
        organization_id=org.pk,
        feature_code="pos.enabled",
        expected_type=FeatureType.BOOLEAN,
    )
    with pytest.raises(EntitlementDenied):
        require_entitlement(**kwargs)
    grant = PlanEntitlement.objects.create(
        plan_version=price.plan_version,
        feature=Feature.objects.get(code="pos.enabled"),
        is_enabled=False,
    )
    with pytest.raises(EntitlementDenied):
        require_entitlement(**kwargs)
    grant.is_enabled = True
    grant.save()
    assert require_entitlement(**kwargs).subscription_id == sub.pk


@pytest.mark.parametrize("limit", [None, 0, 3])
def test_resource_capacity(limit):
    org = make_org()
    price = make_price()
    make_subscription(org, price).save()
    PlanEntitlement.objects.create(
        plan_version=price.plan_version,
        feature=Feature.objects.get(code="stores.max_count"),
        limit=limit,
    )
    grant = require_entitlement(
        organization_id=org.pk,
        feature_code="stores.max_count",
        expected_type=FeatureType.RESOURCE_LIMIT,
    )
    if limit == 0:
        with pytest.raises(EntitlementDenied):
            require_capacity(grant, current=0)
    else:
        require_capacity(grant, current=2)
    if limit == 3:
        with pytest.raises(EntitlementDenied):
            require_capacity(grant, current=3)


def test_expired_trial_and_past_due_deny():
    org = make_org()
    price = make_price()
    now = timezone.now()
    sub = make_subscription(
        org,
        price,
        status="trialing",
        started_at=now - timedelta(days=2),
        current_period_start=now - timedelta(days=2),
        trial_ends_at=now - timedelta(days=1),
    )
    sub.save()
    PlanEntitlement.objects.create(
        plan_version=price.plan_version, feature=Feature.objects.get(code="pos.enabled")
    )
    kwargs = dict(
        organization_id=org.pk,
        feature_code="pos.enabled",
        expected_type=FeatureType.BOOLEAN,
        at=now,
    )
    with pytest.raises(EntitlementDenied):
        require_entitlement(**kwargs)
    sub.status = "past_due"
    sub.save()
    with pytest.raises(EntitlementDenied):
        require_entitlement(**kwargs)
    sub.status = "active"
    sub.save()
    assert require_entitlement(**kwargs).subscription_id == sub.pk
