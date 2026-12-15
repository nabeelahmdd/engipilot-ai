import pytest

from modules.accounts.models import User
from modules.core.models import ArchivableModel, AuditedModel, BaseModel


def test_shared_models_are_abstract() -> None:
    assert BaseModel._meta.abstract
    assert AuditedModel._meta.abstract
    assert ArchivableModel._meta.abstract


@pytest.mark.django_db
def test_uuid_and_timestamps() -> None:
    first = User.objects.create_user(email="first@example.com")
    second = User.objects.create_user(email="second@example.com")
    assert first.uuid != second.uuid
    assert first.created_at is not None
    assert first.updated_at >= first.created_at
