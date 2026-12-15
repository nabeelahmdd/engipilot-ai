import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.catalog.models import Brand
from tests.import_fixtures import make_commit, make_import, make_row

pytestmark = pytest.mark.django_db


def test_selective_commit_schema():
    data = make_import()
    row = make_row(data)
    other = make_row(data, 2)
    commit = make_commit(data, row)
    commit.full_clean()
    assert commit.selected_rows == [str(row.uuid)]
    assert other.applied_commit is None
    assert not Brand.objects.filter(organization=data[0]).exists()
    commit.status = "completed"
    commit.started_at = timezone.now()
    commit.committed_at = timezone.now()
    commit.created_count = 1
    commit.full_clean()
    commit.save()
    brand = Brand.objects.create(organization=data[0], name="Honda", slug="honda")
    row.object_id = brand.pk
    row.status = "committed"
    row.committed_at = timezone.now()
    row.committed_revision = 1
    row.applied_commit = commit
    row.applied_data = row.created_data
    row.full_clean()
    row.save()
    assert commit.applied_rows.count() == 1
    assert other.status == "pending"


def test_commit_revisions_and_operation_uniqueness():
    data = make_import()
    row = make_row(data)
    commit = make_commit(data, row)
    commit.requested_revisions = {}
    with pytest.raises(ValidationError, match="review revision"):
        commit.full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_commit(data, row, operation_id=commit.operation_id)


def test_commit_must_be_atomic_in_success_counts():
    data = make_import()
    commit = make_commit(data, make_row(data))
    commit.created_count = 1
    with pytest.raises(IntegrityError), transaction.atomic():
        commit.save()


def test_row_commit_requires_revision_and_target():
    row = make_row(make_import())
    row.status = "committed"
    with pytest.raises(IntegrityError), transaction.atomic():
        row.save()
