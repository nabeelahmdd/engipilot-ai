"""Minimal deterministic factories for tenant model tests."""

from modules.accounts.models import User
from modules.organizations.models import (
    Organization,
    OrganizationMembership,
    Role,
    Store,
)


def make_org(slug: str = "hardware-business") -> Organization:
    return Organization.objects.create(
        name=slug,
        slug=slug,
        country_code="IN",
        currency_code="INR",
        timezone="Asia/Kolkata",
    )


def make_store(organization: Organization, code: str = "MAIN") -> Store:
    return Store.objects.create(
        organization=organization,
        name=code,
        code=code,
        country_code="IN",
        timezone="Asia/Kolkata",
    )


def make_member(
    organization: Organization, user: User, role: str = "ORG_MEMBER"
) -> OrganizationMembership:
    return OrganizationMembership.objects.create(
        organization=organization, user=user, role=Role.objects.get(code=role)
    )
