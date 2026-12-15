"""Default-deny business authorization independent of HTTP transport."""

from dataclasses import dataclass
from uuid import UUID

from django.core.exceptions import ObjectDoesNotExist, PermissionDenied

from modules.accounts.models import User
from modules.organizations.choices import (
    MembershipStatus,
    OrganizationStatus,
    RoleScope,
)
from modules.organizations.constants import ORG_ADMIN, OWNER
from modules.organizations.models import (
    OrganizationMembership,
    RolePermission,
    Store,
    StoreMembership,
)


class ScopeNotFound(ObjectDoesNotExist):
    """A tenant or store is not visible to the actor."""


@dataclass(frozen=True, slots=True)
class AccessScope:
    user_id: int
    organization_id: int
    organization_membership_id: int
    store_id: int | None


def authorize(
    *,
    actor: User,
    organization_uuid: UUID,
    permission: str,
    store_uuid: UUID | None = None,
) -> AccessScope:
    """Resolve scope and permission from current database state, not client claims."""
    if actor.pk is None:
        raise PermissionDenied("Authentication required.")
    if not User.objects.filter(pk=actor.pk, is_active=True).exists():
        raise PermissionDenied("Authentication required.")
    membership = (
        OrganizationMembership.objects.select_related("role")
        .filter(
            organization__uuid=organization_uuid,
            organization__archived_at__isnull=True,
            organization__status=OrganizationStatus.ACTIVE,
            user_id=actor.pk,
            status=MembershipStatus.ACTIVE,
            role__scope=RoleScope.ORGANIZATION,
        )
        .first()
    )
    if membership is None:
        raise ScopeNotFound("Scope not found.")

    role_id = membership.role_id
    store_id: int | None = None
    if store_uuid is not None:
        store = Store.objects.filter(
            uuid=store_uuid,
            organization_id=membership.organization_id,
            archived_at__isnull=True,
            status=OrganizationStatus.ACTIVE,
        ).first()
        if store is None:
            raise ScopeNotFound("Scope not found.")
        store_id = store.pk
        if membership.role.code not in (OWNER, ORG_ADMIN):
            store_member = StoreMembership.objects.filter(
                organization_id=membership.organization_id,
                organization_membership_id=membership.pk,
                store_id=store_id,
                status=MembershipStatus.ACTIVE,
                role__scope=RoleScope.STORE,
            ).first()
            if store_member is None:
                raise ScopeNotFound("Scope not found.")
            role_id = store_member.role_id

    if not RolePermission.objects.filter(
        role_id=role_id, permission__code=permission
    ).exists():
        raise PermissionDenied("Permission denied.")
    return AccessScope(
        user_id=actor.pk,
        organization_id=membership.organization_id,
        organization_membership_id=membership.pk,
        store_id=store_id,
    )
