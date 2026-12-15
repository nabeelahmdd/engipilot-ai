"""Email identity proof and password recovery, independent of HTTP transport."""

from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.accounts.managers import normalize_email
from modules.accounts.models import IdentityChallenge, IdentityPurpose, User


class InvalidChallenge(ValidationError):
    """Invalid, expired, consumed, or no longer eligible proof."""


def digest(token: str) -> str:
    return sha256(token.encode("ascii")).hexdigest()


def issue_challenge(email: str, purpose: IdentityPurpose) -> str | None:
    """Return a secret only to the delivery layer, never the public response."""
    normalized = normalize_email(email)
    if normalized is None or len(normalized) > 254:
        raise ValidationError("Invalid email.")
    user = User.objects.filter(email=normalized).first()
    if purpose == IdentityPurpose.REGISTER:
        if user is not None:
            return None
    elif purpose == IdentityPurpose.RESET:
        if (
            user is None
            or not user.is_active
            or user.email_verified_at is None
            or user.is_staff
            or user.is_superuser
        ):
            return None
    else:
        raise ValueError("Unsupported identity purpose.")
    token = token_urlsafe(32)
    IdentityChallenge.objects.create(
        purpose=purpose,
        email=normalized,
        token_digest=digest(token),
        user=user,
        auth_version=user.auth_version if user is not None else None,
        expires_at=timezone.now() + timedelta(minutes=15),
    )
    return token


@transaction.atomic
def complete_challenge(*, token: str, password: str, purpose: IdentityPurpose) -> User:
    if len(token) != 43 or not token.isascii() or not 1 <= len(password) <= 1024:
        raise InvalidChallenge("Invalid proof.")
    challenge = (
        IdentityChallenge.objects.select_for_update()
        .filter(token_digest=digest(token), purpose=purpose, consumed_at__isnull=True)
        .first()
    )
    now = timezone.now()
    if challenge is None or challenge.expires_at <= now:
        raise InvalidChallenge("Invalid proof.")
    if purpose == IdentityPurpose.REGISTER:
        if User.objects.filter(email=challenge.email).exists():
            raise InvalidChallenge("Invalid proof.")
        candidate = User(email=challenge.email, email_verified_at=now)
        validate_password(password, user=candidate)
        user = User.objects.create_user(
            challenge.email, password, email_verified_at=now
        )
    elif purpose == IdentityPurpose.RESET:
        if challenge.user_id is None or challenge.auth_version is None:
            raise InvalidChallenge("Invalid proof.")
        reset_user = (
            User.objects.select_for_update()
            .filter(
                pk=challenge.user_id,
                email=challenge.email,
                auth_version=challenge.auth_version,
                is_active=True,
                email_verified_at__isnull=False,
                is_staff=False,
                is_superuser=False,
            )
            .first()
        )
        if reset_user is None:
            raise InvalidChallenge("Invalid proof.")
        user = reset_user
        validate_password(password, user=user)
        user.set_password(password)
        user.auth_version += 1
        user.save(update_fields=["password", "auth_version", "updated_at"])
    else:
        raise InvalidChallenge("Invalid proof.")
    # Recheck time after password hashing and lock waits.
    now = timezone.now()
    if challenge.expires_at <= now:
        raise InvalidChallenge("Invalid proof.")
    challenge.consumed_at = now
    challenge.save(update_fields=["consumed_at"])
    return user


def purge_expired_challenges() -> int:
    cutoff = timezone.now() - timedelta(days=2)
    deleted, _ = IdentityChallenge.objects.filter(expires_at__lt=cutoff).delete()
    return deleted
