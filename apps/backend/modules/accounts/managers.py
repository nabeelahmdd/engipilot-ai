"""Identity normalization and secure user construction."""

import re
from typing import TYPE_CHECKING, Any

from django.contrib.auth.base_user import BaseUserManager
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

if TYPE_CHECKING:
    from modules.accounts.models import User


def normalize_email(email: str | None) -> str | None:
    value = email.strip().lower() if email else ""
    if not value:
        return None
    validate_email(value)
    return value


def normalize_mobile(mobile: str | None) -> str | None:
    value = mobile.strip() if mobile else ""
    if not value:
        return None
    if not re.fullmatch(r"\+[1-9][0-9]{1,14}", value):
        raise ValidationError("Mobile must use canonical E.164 format.")
    return value


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    def create_user(
        self,
        email: str | None = None,
        password: str | None = None,
        *,
        mobile: str | None = None,
        **extra_fields: Any,
    ) -> "User":
        is_staff = extra_fields.pop("is_staff", False)
        is_superuser = extra_fields.pop("is_superuser", False)
        if is_staff or is_superuser:
            raise ValueError("Use create_superuser for administrative accounts.")
        user = self.model(
            email=normalize_email(email),
            mobile=normalize_mobile(mobile),
            is_staff=False,
            is_superuser=False,
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":
        if not normalize_email(email) or not password:
            raise ValueError("Superuser requires an email and password.")
        for field in ("is_staff", "is_superuser", "is_active"):
            if extra_fields.setdefault(field, True) is not True:
                raise ValueError(f"Superuser must have {field}=True.")
        user = self.model(email=normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def get_by_natural_key(self, username: str | None) -> "User":
        if not username or not username.strip():
            raise self.model.DoesNotExist
        return self.get(email=username.strip().lower())

    async def aget_by_natural_key(self, username: str | None) -> "User":
        if not username or not username.strip():
            raise self.model.DoesNotExist
        return await self.aget(email=username.strip().lower())
