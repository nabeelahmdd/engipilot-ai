import pytest
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.accounts.models import User


@pytest.mark.django_db
def test_normalized_email_and_argon2_password() -> None:
    user = User.objects.create_user("  Test@EXAMPLE.COM ", "StrongExamplePassword123!")
    assert user.email == "test@example.com"
    assert user.check_password("StrongExamplePassword123!")
    assert user.password.startswith("argon2$")
    assert (
        authenticate(username="TEST@example.com", password="StrongExamplePassword123!")
        == user
    )
    assert not user.is_staff
    assert not user.is_superuser
    assert not user.has_perm("accounts.change_user")


@pytest.mark.django_db
def test_mobile_only_user() -> None:
    user = User.objects.create_user(mobile="+919876543210")
    assert user.email is None
    assert user.mobile == "+919876543210"
    assert not user.has_usable_password()


@pytest.mark.django_db
@pytest.mark.parametrize("kwargs", [{}, {"mobile": "123"}, {"email": "invalid"}])
def test_invalid_identity(kwargs: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        User.objects.create_user(**kwargs)


@pytest.mark.django_db
def test_duplicate_email_and_mobile() -> None:
    User.objects.create_user("test@example.com", mobile="+919876543210")
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user("TEST@example.com")
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user(mobile="+919876543210")


@pytest.mark.django_db
def test_database_rejects_missing_identifier_on_bulk_create() -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.bulk_create([User()])


@pytest.mark.django_db
def test_superuser_flags() -> None:
    with pytest.raises(ValueError):
        User.objects.create_superuser("admin@example.com", "example", is_staff=False)
    with pytest.raises(ValueError):
        User.objects.create_user("admin@example.com", is_staff=True)
    user = User.objects.create_superuser(
        "admin@example.com", "StrongExamplePassword123!"
    )
    assert user.is_staff and user.is_superuser and user.is_active
