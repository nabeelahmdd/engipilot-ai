import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.catalog.models import Brand
from tests.import_fixtures import make_import, make_row

pytestmark = pytest.mark.django_db


def test_created_and_modified_staging_does_not_write_business_data():
    data = make_import()
    row = make_row(data)
    row.full_clean()
    assert row.content_object is None
    assert not Brand.objects.filter(organization=data[0]).exists()
    brand = Brand.objects.create(organization=data[0], name="Old", slug="honda")
    update = make_row(
        data,
        2,
        action="update",
        object_id=brand.pk,
        created_data={},
        modified_data={"name": {"old": "Old", "new": "New"}},
        existing_data={"name": "Old"},
    )
    update.full_clean()
    assert update.content_object == brand
    brand.refresh_from_db()
    assert brand.name == "Old"


def test_row_action_shape_and_json_database_check():
    data = make_import()
    row = make_row(data)
    row.modified_data = {"name": {"old": "A", "new": "B"}}
    with pytest.raises(ValidationError, match="only created data"):
        row.full_clean()
    row.modified_data = {}
    row.raw_data = []
    with pytest.raises(IntegrityError), transaction.atomic():
        row.save()


def test_modified_data_requires_old_and_new():
    data = make_import()
    row = make_row(
        data,
        action="update",
        object_id=1,
        created_data={},
        modified_data={"name": "New"},
    )
    with pytest.raises(ValidationError, match="old and new"):
        row.full_clean()


def test_duplicate_row_and_uncommitted_applied_values():
    data = make_import()
    row = make_row(data)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_row(data)
    row.applied_data = {"name": "Honda"}
    with pytest.raises(IntegrityError), transaction.atomic():
        row.save()


def test_invalid_row_cannot_be_approved():
    row = make_row(
        make_import(),
        action="invalid",
        status="approved",
        validation_errors={"name": "Required"},
    )
    with pytest.raises(ValidationError, match="Invalid change row"):
        row.full_clean()
