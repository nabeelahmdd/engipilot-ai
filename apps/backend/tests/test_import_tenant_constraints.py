from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from modules.billing.models import Feature
from modules.imports.models import ImportFieldReview
from modules.organizations.models import RolePermission
from tests.import_fixtures import make_commit, make_import, make_row

pytestmark = pytest.mark.django_db


def test_job_version_tenant_consistency():
    first = make_import("first")
    second = make_import("second")
    job = first[-1]
    job.template_version = second[3]
    with pytest.raises(IntegrityError), transaction.atomic():
        job.save()


def test_review_must_match_row_template_version():
    first = make_import("first")
    second = make_import("second")
    row = make_row(first)
    with pytest.raises(IntegrityError), transaction.atomic():
        ImportFieldReview.objects.create(
            organization=first[0],
            import_row=row,
            template_version=first[3],
            template_field=second[4]["name"],
        )


def test_applied_commit_must_match_job():
    first = make_import("first")
    second = make_import("second")
    row = make_row(first)
    commit = make_commit(second, make_row(second))
    row.applied_commit = commit
    with pytest.raises(IntegrityError), transaction.atomic():
        row.save()


def test_import_permissions_and_xlsx_seed():
    feature = Feature.objects.get(code="imports.xlsx")
    assert feature.feature_type == "boolean"
    assert RolePermission.objects.filter(
        role__code="OWNER", permission__code="import.commit"
    ).exists()
    assert not RolePermission.objects.filter(
        role__code="INVENTORY_CLERK", permission__code="import.commit"
    ).exists()
    migration = import_module("modules.imports.migrations.0003_seed_import_registry")
    count = RolePermission.objects.count()
    with connection.schema_editor(atomic=False) as editor:
        migration.seed_permissions(apps, editor)
        migration.seed_permissions(apps, editor)
    assert RolePermission.objects.count() == count
