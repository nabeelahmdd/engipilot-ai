"""Application identities; business roles belong to future memberships."""

from typing import Any, ClassVar

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower, Trim

from modules.accounts.managers import UserManager, normalize_email, normalize_mobile
from modules.core.models import BaseModel


class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    email = models.EmailField(max_length=254, unique=True, null=True, blank=True)
    mobile = models.CharField(max_length=16, unique=True, null=True, blank=True)
    first_name = models.CharField(max_length=150, blank=True, default="")
    last_name = models.CharField(max_length=150, blank=True, default="")
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    mobile_verified_at = models.DateTimeField(null=True, blank=True)
    auth_version = models.PositiveBigIntegerField(default=1)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: ClassVar[list[str]] = []
    EMAIL_FIELD = "email"

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(email__isnull=False)
                | models.Q(mobile__isnull=False),
                name="accounts_user_has_identifier",
            ),
            models.CheckConstraint(
                condition=models.Q(email__isnull=True)
                | (
                    ~models.Q(email="")
                    & models.Q(email=Lower("email"))
                    & models.Q(email=Trim("email"))
                ),
                name="accounts_user_email_normalized",
            ),
            models.CheckConstraint(
                condition=models.Q(mobile__isnull=True)
                | models.Q(mobile__regex=r"^\+[1-9][0-9]{1,14}$"),
                name="accounts_user_mobile_canonical",
            ),
            models.CheckConstraint(
                condition=models.Q(auth_version__gte=1),
                name="accounts_user_auth_version_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(email_verified_at__isnull=True)
                | models.Q(email__isnull=False),
                name="accounts_user_verified_email_present",
            ),
            models.CheckConstraint(
                condition=models.Q(mobile_verified_at__isnull=True)
                | models.Q(mobile__isnull=False),
                name="accounts_user_verified_mobile_present",
            ),
        ]

    def _normalize_identifiers(self) -> None:
        self.email = normalize_email(self.email)
        self.mobile = normalize_mobile(self.mobile)
        if self.email is None and self.mobile is None:
            raise ValidationError(
                "At least one email or mobile identifier is required."
            )

    def clean(self) -> None:
        super().clean()
        self._normalize_identifiers()

    def save(self, *args: Any, **kwargs: Any) -> None:
        self._normalize_identifiers()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.email or self.mobile or str(self.uuid)

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self) -> str:
        return self.first_name or self.email or self.mobile or str(self.uuid)


class LoginAttemptBucket(models.Model):
    """Short-lived, shared rate-limit counter; no raw identifier or IP stored."""

    key = models.CharField(max_length=64, primary_key=True)
    window_start = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)

    class Meta:
        indexes = [
            models.Index(fields=["window_start"], name="accounts_attempt_window_idx"),
        ]


class IdentityPurpose(models.TextChoices):
    REGISTER = "register", "Registration"
    RESET = "reset", "Password reset"


class IdentityChallenge(models.Model):
    """Expiring one-use email proof; plaintext tokens are never persisted."""

    purpose = models.CharField(max_length=12, choices=IdentityPurpose.choices)
    email = models.EmailField(max_length=254)
    token_digest = models.CharField(max_length=64, unique=True)
    user = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="identity_challenges",
    )
    auth_version = models.PositiveBigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["expires_at"], name="accounts_identity_expiry_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        purpose=IdentityPurpose.REGISTER,
                        user__isnull=True,
                        auth_version__isnull=True,
                    )
                    | models.Q(
                        purpose=IdentityPurpose.RESET,
                        user__isnull=False,
                        auth_version__gte=1,
                        auth_version__isnull=False,
                    )
                ),
                name="accounts_identity_purpose_shape",
            ),
            models.CheckConstraint(
                condition=models.Q(token_digest__regex=r"^[0-9a-f]{64}$"),
                name="accounts_identity_digest",
            ),
            models.CheckConstraint(
                condition=models.Q(email=Lower("email"), email__gt=""),
                name="accounts_identity_email",
            ),
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("created_at")),
                name="accounts_identity_expiry",
            ),
            models.CheckConstraint(
                condition=models.Q(consumed_at__isnull=True)
                | models.Q(
                    consumed_at__gte=models.F("created_at"),
                    consumed_at__lt=models.F("expires_at"),
                ),
                name="accounts_identity_consumption",
            ),
        ]
