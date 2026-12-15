"""Initial organization, store, membership and RBAC schema."""

import uuid

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import migrations, models
from django.db.models.functions import Lower, Trim
from django.utils import timezone

import modules.organizations.validators


class Migration(migrations.Migration):
    initial = True

    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name="Organization",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "uuid",
                    models.UUIDField(default=uuid.uuid4, unique=True, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                ("archived_at", models.DateTimeField(null=True, blank=True)),
                ("name", models.CharField(max_length=255)),
                ("slug", models.SlugField(max_length=100, unique=True)),
                (
                    "legal_name",
                    models.CharField(max_length=255, blank=True, default=""),
                ),
                ("email", models.EmailField(max_length=254, blank=True, default="")),
                (
                    "mobile",
                    models.CharField(
                        max_length=16,
                        blank=True,
                        default="",
                        validators=[RegexValidator(r"^\+[1-9][0-9]{1,14}$")],
                    ),
                ),
                ("website", models.URLField(max_length=500, blank=True, default="")),
                (
                    "country_code",
                    models.CharField(
                        max_length=2, validators=[RegexValidator(r"^[A-Z]{2}$")]
                    ),
                ),
                (
                    "currency_code",
                    models.CharField(
                        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
                    ),
                ),
                (
                    "timezone",
                    models.CharField(
                        max_length=64,
                        default="UTC",
                        validators=[modules.organizations.validators.validate_timezone],
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        max_length=12,
                        choices=[
                            ("active", "Active"),
                            ("suspended", "Suspended"),
                            ("closed", "Closed"),
                        ],
                        default="active",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            status__in=["active", "suspended", "closed"]
                        ),
                        name="org_status_valid",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(slug=Lower("slug")) & ~models.Q(slug=""),
                        name="org_slug_lowercase",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="Role",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "uuid",
                    models.UUIDField(default=uuid.uuid4, unique=True, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=100)),
                (
                    "code",
                    models.CharField(
                        max_length=64,
                        unique=True,
                        validators=[RegexValidator(r"^[A-Z][A-Z0-9_]*$")],
                    ),
                ),
                (
                    "scope",
                    models.CharField(
                        max_length=16,
                        choices=[("organization", "Organization"), ("store", "Store")],
                    ),
                ),
                ("description", models.TextField(blank=True, default="")),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(scope__in=["organization", "store"]),
                        name="org_role_scope_valid",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="Permission",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "uuid",
                    models.UUIDField(default=uuid.uuid4, unique=True, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=120)),
                (
                    "code",
                    models.CharField(
                        max_length=100,
                        unique=True,
                        validators=[RegexValidator(r"^[a-z_]+\.[a-z_]+$")],
                    ),
                ),
                ("description", models.TextField(blank=True, default="")),
            ],
        ),
        migrations.CreateModel(
            name="Store",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "uuid",
                    models.UUIDField(default=uuid.uuid4, unique=True, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                ("archived_at", models.DateTimeField(null=True, blank=True)),
                (
                    "organization",
                    models.ForeignKey(
                        "organizations.organization",
                        on_delete=models.PROTECT,
                        related_name="stores",
                    ),
                ),
                ("name", models.CharField(max_length=255)),
                (
                    "code",
                    models.CharField(
                        max_length=64,
                        validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_-]*$")],
                    ),
                ),
                ("email", models.EmailField(max_length=254, blank=True, default="")),
                (
                    "mobile",
                    models.CharField(
                        max_length=16,
                        blank=True,
                        default="",
                        validators=[RegexValidator(r"^\+[1-9][0-9]{1,14}$")],
                    ),
                ),
                (
                    "address_line_1",
                    models.CharField(max_length=255, blank=True, default=""),
                ),
                (
                    "address_line_2",
                    models.CharField(max_length=255, blank=True, default=""),
                ),
                ("city", models.CharField(max_length=255, blank=True, default="")),
                ("state", models.CharField(max_length=255, blank=True, default="")),
                (
                    "postal_code",
                    models.CharField(max_length=32, blank=True, default=""),
                ),
                (
                    "country_code",
                    models.CharField(
                        max_length=2, validators=[RegexValidator(r"^[A-Z]{2}$")]
                    ),
                ),
                (
                    "timezone",
                    models.CharField(
                        max_length=64,
                        default="UTC",
                        validators=[modules.organizations.validators.validate_timezone],
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        max_length=12,
                        choices=[
                            ("active", "Active"),
                            ("suspended", "Suspended"),
                            ("closed", "Closed"),
                        ],
                        default="active",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            status__in=["active", "suspended", "closed"]
                        ),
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
                ],
            },
        ),
        migrations.CreateModel(
            name="OrganizationMembership",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "uuid",
                    models.UUIDField(default=uuid.uuid4, unique=True, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        "organizations.organization",
                        on_delete=models.PROTECT,
                        related_name="memberships",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.PROTECT,
                        related_name="organization_memberships",
                    ),
                ),
                (
                    "role",
                    models.ForeignKey(
                        "organizations.role",
                        on_delete=models.PROTECT,
                        related_name="organization_memberships",
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        max_length=12,
                        choices=[
                            ("active", "Active"),
                            ("suspended", "Suspended"),
                            ("revoked", "Revoked"),
                        ],
                        default="active",
                    ),
                ),
                ("joined_at", models.DateTimeField(default=timezone.now)),
                ("revoked_at", models.DateTimeField(null=True, blank=True)),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            status__in=["active", "suspended", "revoked"]
                        ),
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
                            models.Q(status="revoked", revoked_at__isnull=False)
                            | (
                                ~models.Q(status="revoked")
                                & models.Q(revoked_at__isnull=True)
                            )
                        ),
                        name="org_membership_revoked_state",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="StoreMembership",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "uuid",
                    models.UUIDField(default=uuid.uuid4, unique=True, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        "organizations.organization",
                        on_delete=models.PROTECT,
                        related_name="store_memberships",
                    ),
                ),
                (
                    "organization_membership",
                    models.ForeignKey(
                        "organizations.organizationmembership",
                        on_delete=models.PROTECT,
                        related_name="store_memberships",
                    ),
                ),
                (
                    "store",
                    models.ForeignKey(
                        "organizations.store",
                        on_delete=models.PROTECT,
                        related_name="memberships",
                    ),
                ),
                (
                    "role",
                    models.ForeignKey(
                        "organizations.role",
                        on_delete=models.PROTECT,
                        related_name="store_memberships",
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        max_length=12,
                        choices=[
                            ("active", "Active"),
                            ("suspended", "Suspended"),
                            ("revoked", "Revoked"),
                        ],
                        default="active",
                    ),
                ),
                ("joined_at", models.DateTimeField(default=timezone.now)),
                ("revoked_at", models.DateTimeField(null=True, blank=True)),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            status__in=["active", "suspended", "revoked"]
                        ),
                        name="org_store_member_status_valid",
                    ),
                    models.UniqueConstraint(
                        fields=["organization_membership", "store"],
                        name="org_store_membership_unique",
                    ),
                    models.CheckConstraint(
                        condition=(
                            models.Q(status="revoked", revoked_at__isnull=False)
                            | (
                                ~models.Q(status="revoked")
                                & models.Q(revoked_at__isnull=True)
                            )
                        ),
                        name="org_store_member_revoked_state",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="RolePermission",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "uuid",
                    models.UUIDField(default=uuid.uuid4, unique=True, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "role",
                    models.ForeignKey(
                        "organizations.role",
                        on_delete=models.PROTECT,
                        related_name="role_permissions",
                    ),
                ),
                (
                    "permission",
                    models.ForeignKey(
                        "organizations.permission",
                        on_delete=models.PROTECT,
                        related_name="role_permissions",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=["role", "permission"],
                        name="org_role_permission_unique",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="Invitation",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "uuid",
                    models.UUIDField(default=uuid.uuid4, unique=True, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.SET_NULL,
                        null=True,
                        blank=True,
                        related_name="+",
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        "organizations.organization",
                        on_delete=models.PROTECT,
                        related_name="invitations",
                    ),
                ),
                (
                    "store",
                    models.ForeignKey(
                        "organizations.store",
                        on_delete=models.PROTECT,
                        related_name="invitations",
                        null=True,
                        blank=True,
                    ),
                ),
                (
                    "role",
                    models.ForeignKey(
                        "organizations.role",
                        on_delete=models.PROTECT,
                        related_name="invitations",
                    ),
                ),
                ("email", models.EmailField(max_length=254, null=True, blank=True)),
                (
                    "mobile",
                    models.CharField(
                        max_length=16,
                        null=True,
                        blank=True,
                        validators=[RegexValidator(r"^\+[1-9][0-9]{1,14}$")],
                    ),
                ),
                (
                    "token_digest",
                    models.CharField(
                        max_length=64,
                        unique=True,
                        validators=[RegexValidator(r"^[0-9a-f]{64}$")],
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        max_length=12,
                        choices=[
                            ("pending", "Pending"),
                            ("accepted", "Accepted"),
                            ("expired", "Expired"),
                            ("revoked", "Revoked"),
                        ],
                        default="pending",
                    ),
                ),
                ("expires_at", models.DateTimeField()),
                (
                    "invited_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.PROTECT,
                        related_name="issued_organization_invitations",
                    ),
                ),
                (
                    "accepted_by",
                    models.ForeignKey(
                        settings.AUTH_USER_MODEL,
                        on_delete=models.PROTECT,
                        related_name="accepted_organization_invitations",
                        null=True,
                        blank=True,
                    ),
                ),
                ("accepted_at", models.DateTimeField(null=True, blank=True)),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            status__in=["pending", "accepted", "expired", "revoked"]
                        ),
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
                        | (
                            models.Q(email=Lower("email"))
                            & models.Q(email=Trim("email"))
                        ),
                        name="org_invitation_email_normalized",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(token_digest__regex=r"^[0-9a-f]{64}$"),
                        name="org_invitation_token_digest",
                    ),
                    models.CheckConstraint(
                        condition=(
                            models.Q(
                                status="accepted",
                                accepted_by__isnull=False,
                                accepted_at__isnull=False,
                            )
                            | (
                                ~models.Q(status="accepted")
                                & models.Q(
                                    accepted_by__isnull=True, accepted_at__isnull=True
                                )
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
                ],
            },
        ),
    ]
