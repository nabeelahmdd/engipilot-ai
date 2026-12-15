"""Tenant, location, membership and business RBAC schema."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower, Trim
from django.utils import timezone

from modules.accounts.managers import normalize_email, normalize_mobile
from modules.core.models import ArchivableModel, AuditedModel, BaseModel
from modules.organizations.choices import (
    InvitationStatus,
    MembershipStatus,
    OrganizationStatus,
    RoleScope,
)
from modules.organizations.constants import OWNER
from modules.organizations.validators import validate_timezone


class Organization(ArchivableModel):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=100, unique=True)
    legal_name = models.CharField(max_length=255, blank=True, default="")
    email = models.EmailField(max_length=254, blank=True, default="")
    mobile = models.CharField(
        max_length=16,
        blank=True,
        default="",
        validators=[RegexValidator(r"^\+[1-9][0-9]{1,14}$")],
    )
    website = models.URLField(max_length=500, blank=True, default="")
    country_code = models.CharField(
        max_length=2, validators=[RegexValidator(r"^[A-Z]{2}$")]
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    timezone = models.CharField(
        max_length=64, default="UTC", validators=[validate_timezone]
    )
    status = models.CharField(
        max_length=12,
        choices=OrganizationStatus.choices,
        default=OrganizationStatus.ACTIVE,
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=OrganizationStatus.values),
                name="org_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(slug=Lower("slug")) & ~models.Q(slug=""),
                name="org_slug_lowercase",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Role(BaseModel):
    name = models.CharField(max_length=100)
    code = models.CharField(
        max_length=64, unique=True, validators=[RegexValidator(r"^[A-Z][A-Z0-9_]*$")]
    )
    scope = models.CharField(max_length=16, choices=RoleScope.choices)
    description = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(scope__in=RoleScope.values),
                name="org_role_scope_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.code


class Permission(BaseModel):
    name = models.CharField(max_length=120)
    code = models.CharField(
        max_length=100, unique=True, validators=[RegexValidator(r"^[a-z_]+\.[a-z_]+$")]
    )
    description = models.TextField(blank=True, default="")

    def __str__(self) -> str:
        return self.code


class Store(ArchivableModel):
    organization = models.ForeignKey(
        "Organization",
        on_delete=models.PROTECT,
        related_name="stores",
    )
    name = models.CharField(max_length=255)
    code = models.CharField(
        max_length=64, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_-]*$")]
    )
    email = models.EmailField(max_length=254, blank=True, default="")
    mobile = models.CharField(
        max_length=16,
        blank=True,
        default="",
        validators=[RegexValidator(r"^\+[1-9][0-9]{1,14}$")],
    )
    address_line_1 = models.CharField(max_length=255, blank=True, default="")
    address_line_2 = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=255, blank=True, default="")
    state = models.CharField(max_length=255, blank=True, default="")
    postal_code = models.CharField(max_length=32, blank=True, default="")
    country_code = models.CharField(
        max_length=2, validators=[RegexValidator(r"^[A-Z]{2}$")]
    )
    timezone = models.CharField(
        max_length=64, default="UTC", validators=[validate_timezone]
    )
    status = models.CharField(
        max_length=12,
        choices=OrganizationStatus.choices,
        default=OrganizationStatus.ACTIVE,
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=OrganizationStatus.values),
                name="org_store_status_valid",
            ),
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="org_store_code_unique",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"],
                name="org_store_id_tenant_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_-]*$"),
                name="org_store_code_canonical",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class OrganizationMembership(AuditedModel):
    organization = models.ForeignKey(
        "Organization",
        on_delete=models.PROTECT,
        related_name="memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="organization_memberships",
    )
    role = models.ForeignKey(
        "Role",
        on_delete=models.PROTECT,
        related_name="organization_memberships",
    )
    status = models.CharField(
        max_length=12, choices=MembershipStatus.choices, default=MembershipStatus.ACTIVE
    )
    joined_at = models.DateTimeField(default=timezone.now)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=MembershipStatus.values),
                name="org_membership_status_valid",
            ),
            models.UniqueConstraint(
                fields=["organization", "user"],
                name="org_membership_user_unique",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"],
                name="org_membership_id_tenant_unique",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=MembershipStatus.REVOKED, revoked_at__isnull=False)
                    | (
                        ~models.Q(status=MembershipStatus.REVOKED)
                        & models.Q(revoked_at__isnull=True)
                    )
                ),
                name="org_membership_revoked_state",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        validate_role_scope(self.role_id, RoleScope.ORGANIZATION)


class StoreMembership(AuditedModel):
    organization = models.ForeignKey(
        "Organization",
        on_delete=models.PROTECT,
        related_name="store_memberships",
    )
    organization_membership = models.ForeignKey(
        "OrganizationMembership",
        on_delete=models.PROTECT,
        related_name="store_memberships",
    )
    store = models.ForeignKey(
        "Store",
        on_delete=models.PROTECT,
        related_name="memberships",
    )
    role = models.ForeignKey(
        "Role",
        on_delete=models.PROTECT,
        related_name="store_memberships",
    )
    status = models.CharField(
        max_length=12, choices=MembershipStatus.choices, default=MembershipStatus.ACTIVE
    )
    joined_at = models.DateTimeField(default=timezone.now)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=MembershipStatus.values),
                name="org_store_member_status_valid",
            ),
            models.UniqueConstraint(
                fields=["organization_membership", "store"],
                name="org_store_membership_unique",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=MembershipStatus.REVOKED, revoked_at__isnull=False)
                    | (
                        ~models.Q(status=MembershipStatus.REVOKED)
                        & models.Q(revoked_at__isnull=True)
                    )
                ),
                name="org_store_member_revoked_state",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        validate_role_scope(self.role_id, RoleScope.STORE)
        if (
            self.store_id
            and not Store.objects.filter(
                pk=self.store_id, organization_id=self.organization_id
            ).exists()
        ):
            raise ValidationError({"store": "Store must belong to the organization."})
        if (
            self.organization_membership_id
            and not OrganizationMembership.objects.filter(
                pk=self.organization_membership_id, organization_id=self.organization_id
            ).exists()
        ):
            raise ValidationError(
                {
                    "organization_membership": "Membership tenant mismatch."
                }
            )


class RolePermission(BaseModel):
    role = models.ForeignKey(
        "Role",
        on_delete=models.PROTECT,
        related_name="role_permissions",
    )
    permission = models.ForeignKey(
        "Permission",
        on_delete=models.PROTECT,
        related_name="role_permissions",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["role", "permission"],
                name="org_role_permission_unique",
            ),
        ]


class Invitation(AuditedModel):
    organization = models.ForeignKey(
        "Organization",
        on_delete=models.PROTECT,
        related_name="invitations",
    )
    store = models.ForeignKey(
        "Store",
        on_delete=models.PROTECT,
        related_name="invitations",
        null=True,
        blank=True,
    )
    role = models.ForeignKey(
        "Role",
        on_delete=models.PROTECT,
        related_name="invitations",
    )
    email = models.EmailField(max_length=254, null=True, blank=True)
    mobile = models.CharField(
        max_length=16,
        null=True,
        blank=True,
        validators=[RegexValidator(r"^\+[1-9][0-9]{1,14}$")],
    )
    token_digest = models.CharField(
        max_length=64, unique=True, validators=[RegexValidator(r"^[0-9a-f]{64}$")]
    )
    status = models.CharField(
        max_length=12,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
    )
    expires_at = models.DateTimeField()
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="issued_organization_invitations",
    )
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="accepted_organization_invitations",
        null=True,
        blank=True,
    )
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=InvitationStatus.values),
                name="org_invitation_status_valid",
            ),
            models.CheckConstraint(
                condition=(
                    (
                        models.Q(email__isnull=False)
                        & ~models.Q(email="")
                        & models.Q(mobile__isnull=True)
                    )
                    | (
                        models.Q(email__isnull=True)
                        & models.Q(mobile__isnull=False)
                        & models.Q(mobile__regex=r"^\+[1-9][0-9]{1,14}$")
                    )
                ),
                name="org_invitation_one_recipient",
            ),
            models.CheckConstraint(
                condition=models.Q(email__isnull=True)
                | (models.Q(email=Lower("email")) & models.Q(email=Trim("email"))),
                name="org_invitation_email_normalized",
            ),
            models.CheckConstraint(
                condition=models.Q(token_digest__regex=r"^[0-9a-f]{64}$"),
                name="org_invitation_token_digest",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status=InvitationStatus.ACCEPTED,
                        accepted_by__isnull=False,
                        accepted_at__isnull=False,
                    )
                    | (
                        ~models.Q(status=InvitationStatus.ACCEPTED)
                        & models.Q(accepted_by__isnull=True, accepted_at__isnull=True)
                    )
                ),
                name="org_invitation_accepted_state",
            ),
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("created_at")),
                name="org_invitation_expiry_order",
            ),
            models.CheckConstraint(
                condition=models.Q(accepted_at__isnull=True)
                | models.Q(accepted_at__lt=models.F("expires_at")),
                name="org_invitation_accept_before_expiry",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        self.email = normalize_email(self.email)
        self.mobile = normalize_mobile(self.mobile)
        if bool(self.email) == bool(self.mobile):
            raise ValidationError("Provide exactly one invitation recipient.")
        scope = RoleScope.STORE if self.store_id else RoleScope.ORGANIZATION
        validate_role_scope(self.role_id, scope)
        if (
            self.store_id
            and not Store.objects.filter(
                pk=self.store_id, organization_id=self.organization_id
            ).exists()
        ):
            raise ValidationError({"store": "Store must belong to the organization."})
        if self.role_id and Role.objects.filter(pk=self.role_id, code=OWNER).exists():
            raise ValidationError(
                {"role": "Ownership cannot be granted by invitation."}
            )


def validate_role_scope(role_id: int | None, expected: RoleScope) -> None:
    """Model-level scope validation; API writes must call full_clean."""
    if role_id is None:
        return
    if not Role.objects.filter(pk=role_id, scope=expected).exists():
        raise ValidationError({"role": f"Role must have {expected.value} scope."})
