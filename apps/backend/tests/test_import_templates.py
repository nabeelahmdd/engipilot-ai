import pytest
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.imports.models import ImportTemplateField
from tests.import_fixtures import make_import

pytestmark = pytest.mark.django_db


def test_template_content_type_must_match():
    _, _, template, _, _, _ = make_import()
    template.full_clean()
    template.content_type = ContentType.objects.get(app_label="accounts", model="user")
    with pytest.raises(ValidationError, match="Content type"):
        template.full_clean()


def test_matching_key_and_required_fields():
    _, _, _, version, fields, _ = make_import()
    version.matching_fields = ["name"]
    with pytest.raises(ValidationError, match="registered unique key"):
        version.full_clean()
    version.matching_fields = ["slug"]
    fields["slug"].is_required = False
    fields["slug"].save()
    with pytest.raises(ValidationError, match="included and required"):
        version.full_clean()


def test_field_matching_and_rules():
    _, _, _, _, fields, _ = make_import()
    field = fields["slug"]
    field.allow_update = True
    with pytest.raises(ValidationError, match="not updateable"):
        field.full_clean()
    field.allow_update = False
    field.validation_rules = {"execute": "arbitrary"}
    with pytest.raises(ValidationError, match="Unsupported validation"):
        field.full_clean()
    field.validation_rules = {}
    field.normalization_rules = {"case": "invalid"}
    with pytest.raises(ValidationError, match="Unsupported case"):
        field.full_clean()


def test_duplicate_columns_and_null_policy():
    org, _, _, version, fields, _ = make_import()
    with pytest.raises(IntegrityError), transaction.atomic():
        ImportTemplateField.objects.create(
            organization=org,
            template_version=version,
            field_name="description",
            column_name="name",
            display_name="Description",
            data_type="text",
        )
    field = fields["name"]
    field.blank_policy = "null"
    with pytest.raises(IntegrityError), transaction.atomic():
        field.save()


def test_version_requires_publication_timestamp():
    _, _, _, version, _, _ = make_import()
    version.published_at = None
    with pytest.raises(IntegrityError), transaction.atomic():
        version.save()
