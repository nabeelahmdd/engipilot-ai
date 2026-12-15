import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from tests.import_fixtures import make_import

pytestmark = pytest.mark.django_db


def test_job_scope_and_counters():
    _, _, _, _, _, job = make_import()
    job.full_clean()
    job.total_rows = 10
    job.created_count = 11
    with pytest.raises(IntegrityError), transaction.atomic():
        job.save()
    job.created_count = 10
    job.scope = "store"
    with pytest.raises(IntegrityError), transaction.atomic():
        job.save()


def test_job_checksum_and_size():
    _, _, _, _, _, job = make_import()
    job.file_checksum = "invalid"
    with pytest.raises(IntegrityError), transaction.atomic():
        job.save()
    job.file_checksum = "b" * 64
    job.file_size = 0
    with pytest.raises(IntegrityError), transaction.atomic():
        job.save()


def test_new_job_requires_published_version():
    _, _, _, version, _, job = make_import()
    version.status = "draft"
    version.published_at = None
    version.published_by = None
    version.save()
    job.pk = None
    job.template_version = version
    with pytest.raises(ValidationError, match="published template"):
        job.full_clean()
