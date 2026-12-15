from uuid import uuid4

from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from modules.accounts.models import User
from modules.imports.models import (
    ImportCommit,
    ImportJob,
    ImportRow,
    ImportTemplate,
    ImportTemplateField,
    ImportTemplateVersion,
)
from tests.organization_fixtures import make_org


def make_import(slug="import-business"):
    org = make_org(slug)
    actor = User.objects.create_user(f"{uuid4().hex}@example.com")
    ct = ContentType.objects.get(app_label="catalog", model="brand")
    template = ImportTemplate.objects.create(
        organization=org,
        content_type=ct,
        registry_key="catalog.brand",
        name="Brand import",
        code="BRANDS",
    )
    version = ImportTemplateVersion.objects.create(
        organization=org,
        template=template,
        content_type=ct,
        scope="organization",
        matching_fields=["slug"],
    )
    fields = {}
    for name in ("slug", "name"):
        fields[name] = ImportTemplateField.objects.create(
            organization=org,
            template_version=version,
            field_name=name,
            column_name=name,
            display_name=name.title(),
            data_type="text",
            is_required=True,
            required_on_create=True,
            allow_update=name != "slug",
        )
    version.status = "published"
    version.published_by = actor
    version.published_at = timezone.now()
    version.schema_fingerprint = "a" * 64
    version.full_clean()
    version.save()
    job = ImportJob.objects.create(
        organization=org,
        template_version=version,
        content_type=ct,
        scope="organization",
        uploaded_by=actor,
        file_storage_key="private/brands.csv",
        original_filename="brands.csv",
        file_checksum="b" * 64,
        file_size=100,
        file_type="csv",
    )
    return org, actor, template, version, fields, job


def make_row(data, number=1, **kwargs):
    org, _, _, version, _, job = data
    fields = dict(
        organization=org,
        import_job=job,
        template_version=version,
        content_type=job.content_type,
        row_number=number,
        action="create",
        raw_data={"slug": "honda", "name": "Honda"},
        cleaned_data={"slug": "honda", "name": "Honda"},
        matching_data={"slug": "honda"},
        created_data={"slug": "honda", "name": "Honda"},
    )
    fields.update(kwargs)
    return ImportRow.objects.create(**fields)


def make_commit(data, row, **kwargs):
    org, actor, _, _, _, job = data
    fields = dict(
        organization=org,
        import_job=job,
        committed_by=actor,
        request_fingerprint="c" * 64,
        commit_type="selected",
        selected_rows=[str(row.uuid)],
        requested_revisions={str(row.uuid): row.review_revision},
        requested_count=1,
    )
    fields.update(kwargs)
    return ImportCommit.objects.create(**fields)
