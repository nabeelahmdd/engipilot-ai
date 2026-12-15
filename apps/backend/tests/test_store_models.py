import pytest
from django.db import IntegrityError, transaction

from tests.organization_fixtures import make_org, make_store

pytestmark = pytest.mark.django_db


def test_store_code_is_unique_per_organization() -> None:
    first = make_org("first")
    second = make_org("second")
    make_store(first)
    make_store(second)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_store(first)


def test_store_code_is_canonical() -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        make_store(make_org(), "lowercase")


def test_store_status_is_constrained() -> None:
    store = make_store(make_org())
    store.status = "unknown"
    with pytest.raises(IntegrityError), transaction.atomic():
        store.save()
