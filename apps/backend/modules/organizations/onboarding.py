"""Create a tenant and its initial owner as one database operation."""

from django.core.exceptions import PermissionDenied
from django.db import transaction

from modules.accounts.models import User
from modules.organizations.constants import OWNER
from modules.organizations.models import Organization, OrganizationMembership, Role


@transaction.atomic
def create_organization(
    *,
    actor: User,
    name: str,
    slug: str,
    country_code: str,
    currency_code: str,
    timezone_name: str,
) -> Organization:
    owner = (
        User.objects.select_for_update()
        .filter(pk=actor.pk, is_active=True, email_verified_at__isnull=False)
        .first()
    )
    if owner is None:
        raise PermissionDenied("Verified active account required.")
    organization = Organization(
        name=name.strip(),
        slug=slug.strip().lower(),
        country_code=country_code.strip().upper(),
        currency_code=currency_code.strip().upper(),
        timezone=timezone_name,
        created_by=owner,
        updated_by=owner,
    )
    organization.full_clean()
    organization.save()
    membership = OrganizationMembership(
        organization=organization,
        user=owner,
        role=Role.objects.get(code=OWNER),
        created_by=owner,
        updated_by=owner,
    )
    membership.full_clean()
    membership.save()
    return organization
