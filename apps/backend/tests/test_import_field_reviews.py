import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.imports.models import ImportFieldReview
from tests.import_fixtures import make_import, make_row

pytestmark = pytest.mark.django_db


def test_edit_resets_approval_and_retains_history():
    data = make_import()
    org, actor, _, version, fields, _ = data
    row = make_row(data)
    review = ImportFieldReview.objects.create(
        organization=org,
        import_row=row,
        template_version=version,
        template_field=fields["name"],
        proposed_value="Honda",
        reviewed_value="Honda",
        decision="approved",
        reviewed_by=actor,
        reviewed_at=timezone.now(),
    )
    review.full_clean()
    row.review_revision = 2
    row.save()
    edited = ImportFieldReview.objects.create(
        organization=org,
        import_row=row,
        template_version=version,
        template_field=fields["name"],
        revision=2,
        proposed_value="Honda",
        reviewed_value="Honda Motors",
    )
    edited.full_clean()
    assert row.field_reviews.count() == 2
    assert edited.decision == "pending"
    review.refresh_from_db()
    assert review.reviewed_value == "Honda"
    assert review.decision == "approved"


def test_review_requires_actor_and_unique_revision():
    data = make_import()
    org, _, _, version, fields, _ = data
    row = make_row(data)
    review = ImportFieldReview.objects.create(
        organization=org,
        import_row=row,
        template_version=version,
        template_field=fields["name"],
        proposed_value="Honda",
    )
    review.decision = "rejected"
    with pytest.raises(IntegrityError), transaction.atomic():
        review.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        ImportFieldReview.objects.create(
            organization=org,
            import_row=row,
            template_version=version,
            template_field=fields["name"],
        )
