"""Generic import staging schema; business writes are deliberately deferred."""

from uuid import UUID, uuid4

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from modules.core.models import ArchivableModel, AuditedModel
from modules.imports.choices import (
    BlankPolicy,
    CommitStatus,
    CommitType,
    DataType,
    FileType,
    ImportMode,
    ImportScope,
    JobStatus,
    ReviewDecision,
    RowAction,
    RowStatus,
    VersionStatus,
)
from modules.imports.registry import field_metadata, get_target
from modules.imports.validators import (
    validate_digest,
    validate_normalization,
    validate_object,
    validate_rules,
    validate_string_list,
)


class ImportTemplate(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="import_templates",
    )
    content_type = models.ForeignKey(
        "contenttypes.ContentType",
        on_delete=models.PROTECT,
        related_name="import_templates",
    )
    registry_key = models.CharField(max_length=100)
    name = models.CharField(max_length=255)
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    description = models.TextField(blank=True, default="")
    scope = models.CharField(
        max_length=32, choices=ImportScope.choices, default=ImportScope.ORGANIZATION
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"], name="imp_template_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="imp_template_code_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(scope__in=ImportScope.values),
                name="imp_template_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "content_type", "scope", "organization"],
                name="imp_scope_importtemplate_3",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        target = get_target(self.registry_key)
        if self.content_type_id:
            key = f"{self.content_type.app_label}.{self.content_type.model}"
            if key != self.registry_key:
                raise ValidationError("Content type must match registry key.")
        if self.scope != target.scope:
            raise ValidationError("Import scope must match registry.")


class ImportTemplateVersion(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="import_template_versions",
    )
    template = models.ForeignKey(
        "ImportTemplate", on_delete=models.PROTECT, related_name="versions"
    )
    content_type = models.ForeignKey(
        "contenttypes.ContentType",
        on_delete=models.PROTECT,
        related_name="import_template_versions",
    )
    scope = models.CharField(max_length=32, choices=ImportScope.choices)
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=32, choices=VersionStatus.choices, default=VersionStatus.DRAFT
    )
    matching_fields = models.JSONField(
        default=list, blank=True, validators=[validate_string_list]
    )
    import_mode = models.CharField(
        max_length=32, choices=ImportMode.choices, default=ImportMode.UPSERT
    )
    configuration = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    schema_fingerprint = models.CharField(
        max_length=64, validators=[validate_digest], blank=True, default=""
    )
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="published_import_versions",
        null=True,
        blank=True,
    )
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["template", "version"], name="imp_version_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(version__gt=0), name="imp_version_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=VersionStatus.values),
                name="imp_version_status",
            ),
            models.CheckConstraint(
                condition=models.Q(scope__in=ImportScope.values),
                name="imp_version_scope",
            ),
            models.CheckConstraint(
                condition=models.Q(import_mode__in=ImportMode.values),
                name="imp_version_mode",
            ),
            models.CheckConstraint(
                condition=models.Q(schema_fingerprint="")
                | models.Q(schema_fingerprint__regex=r"^[0-9a-f]{64}$"),
                name="imp_version_digest",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status=VersionStatus.DRAFT,
                    published_by__isnull=True,
                    published_at__isnull=True,
                )
                | (
                    ~models.Q(status=VersionStatus.DRAFT)
                    & models.Q(published_by__isnull=False, published_at__isnull=False)
                    & ~models.Q(schema_fingerprint="")
                ),
                name="imp_version_publish_state",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"], name="imp_scope_importtemplateversion_7"
            ),
            models.UniqueConstraint(
                fields=["id", "content_type", "scope", "organization"],
                name="imp_scope_importtemplateversion_8",
            ),
            models.UniqueConstraint(
                fields=["id", "content_type", "organization"],
                name="imp_scope_importtemplateversion_9",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.template_id:
            target = get_target(self.template.registry_key)
            if self.matching_fields != list(target.matching_fields):
                raise ValidationError(
                    "Matching fields must be a registered unique key."
                )
            if self.status != VersionStatus.DRAFT:
                self.validate_publication()

    def validate_publication(self) -> None:
        if not self.pk:
            raise ValidationError("Save draft and configure fields before publishing.")
        target = get_target(self.template.registry_key)
        fields = {field.field_name: field for field in self.fields.all()}
        for name in target.matching_fields:
            if name not in fields or not fields[name].is_required:
                raise ValidationError("Matching fields must be included and required.")
        if self.import_mode != ImportMode.UPDATE:
            for name in target.required_on_create:
                if name not in fields or not fields[name].allow_create:
                    raise ValidationError("Missing required creation fields.")
        for field in fields.values():
            field.full_clean()


class ImportTemplateField(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="import_template_fields",
    )
    template_version = models.ForeignKey(
        "ImportTemplateVersion", on_delete=models.PROTECT, related_name="fields"
    )
    field_name = models.CharField(max_length=100)
    column_name = models.CharField(max_length=150)
    display_name = models.CharField(max_length=150)
    data_type = models.CharField(max_length=32, choices=DataType.choices)
    is_required = models.BooleanField(default=False)
    required_on_create = models.BooleanField(default=False)
    allow_create = models.BooleanField(default=True)
    allow_update = models.BooleanField(default=True)
    allow_null = models.BooleanField(default=False)
    blank_policy = models.CharField(
        max_length=32, choices=BlankPolicy.choices, default=BlankPolicy.SKIP
    )
    has_default = models.BooleanField(default=False)
    default_value = models.JSONField(null=True, blank=True)
    sample_value = models.JSONField(null=True, blank=True)
    validation_rules = models.JSONField(
        default=dict, blank=True, validators=[validate_rules]
    )
    normalization_rules = models.JSONField(
        default=dict, blank=True, validators=[validate_normalization]
    )
    relation_lookup_fields = models.JSONField(
        default=list, blank=True, validators=[validate_string_list]
    )
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["template_version", "field_name"], name="imp_field_name_unique"
            ),
            models.UniqueConstraint(
                fields=["template_version", "column_name"],
                name="imp_field_column_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(data_type__in=DataType.values),
                name="imp_field_data_type",
            ),
            models.CheckConstraint(
                condition=models.Q(blank_policy__in=BlankPolicy.values),
                name="imp_field_blank_policy",
            ),
            models.CheckConstraint(
                condition=models.Q(has_default=True)
                | models.Q(default_value__isnull=True),
                name="imp_field_default_flag",
            ),
            models.CheckConstraint(
                condition=~models.Q(blank_policy=BlankPolicy.NULL)
                | models.Q(allow_null=True),
                name="imp_field_null_policy",
            ),
            models.CheckConstraint(
                condition=~models.Q(blank_policy=BlankPolicy.DEFAULT)
                | models.Q(has_default=True),
                name="imp_field_default_policy",
            ),
            models.CheckConstraint(
                condition=models.Q(allow_create=True)
                | models.Q(allow_update=True)
                | models.Q(is_required=True),
                name="imp_field_access",
            ),
            models.UniqueConstraint(
                fields=["id", "template_version", "organization"],
                name="imp_scope_importtemplatefield_8",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.template_version_id:
            return
        key = self.template_version.template.registry_key
        metadata = field_metadata(key, self.field_name)
        if self.data_type != metadata["data_type"]:
            raise ValidationError("Data type does not match registered field.")
        if self.allow_null and not metadata["allow_null"]:
            raise ValidationError("Field does not permit null.")
        if self.allow_update and not metadata["allow_update"]:
            raise ValidationError("Field is not updateable.")
        if metadata["matching"] and not self.is_required:
            raise ValidationError("Matching field must be required.")
        if self.relation_lookup_fields != metadata["relation_lookup_fields"]:
            raise ValidationError("Relation lookup must match registered resolver.")
        if (
            self.blank_policy == BlankPolicy.EMPTY_STRING
            and self.data_type != DataType.TEXT
        ):
            raise ValidationError("Empty string policy requires text.")
        if self.has_default and self.default_value is None and not self.allow_null:
            raise ValidationError("Null default requires nullable field.")


class ImportJob(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="import_jobs",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="import_jobs",
        null=True,
        blank=True,
    )
    template_version = models.ForeignKey(
        "ImportTemplateVersion", on_delete=models.PROTECT, related_name="jobs"
    )
    content_type = models.ForeignKey(
        "contenttypes.ContentType", on_delete=models.PROTECT, related_name="import_jobs"
    )
    scope = models.CharField(max_length=32, choices=ImportScope.choices)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_import_jobs",
    )
    file_storage_key = models.CharField(max_length=500)
    original_filename = models.CharField(max_length=255)
    file_checksum = models.CharField(max_length=64, validators=[validate_digest])
    file_size = models.PositiveBigIntegerField()
    file_type = models.CharField(max_length=32, choices=FileType.choices)
    status = models.CharField(
        max_length=32, choices=JobStatus.choices, default=JobStatus.UPLOADED
    )
    total_rows = models.PositiveIntegerField(default=0)
    created_count = models.PositiveIntegerField(default=0)
    modified_count = models.PositiveIntegerField(default=0)
    unchanged_count = models.PositiveIntegerField(default=0)
    invalid_count = models.PositiveIntegerField(default=0)
    conflict_count = models.PositiveIntegerField(default=0)
    committed_count = models.PositiveIntegerField(default=0)
    rejected_count = models.PositiveIntegerField(default=0)
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_completed_at = models.DateTimeField(null=True, blank=True)
    error_details = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "status", "-created_at"],
                name="imp_job_org_status_date_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(scope__in=ImportScope.values), name="imp_job_scope"
            ),
            models.CheckConstraint(
                condition=models.Q(file_type__in=FileType.values), name="imp_job_type"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=JobStatus.values), name="imp_job_status"
            ),
            models.CheckConstraint(
                condition=models.Q(file_checksum__regex=r"^[0-9a-f]{64}$"),
                name="imp_job_checksum",
            ),
            models.CheckConstraint(
                condition=models.Q(file_size__gt=0), name="imp_job_file_size"
            ),
            models.CheckConstraint(
                condition=models.Q(scope=ImportScope.ORGANIZATION, store__isnull=True)
                | models.Q(scope=ImportScope.STORE, store__isnull=False),
                name="imp_job_store_scope",
            ),
            models.CheckConstraint(
                condition=models.Q(processing_completed_at__isnull=True)
                | models.Q(
                    processing_started_at__isnull=False,
                    processing_completed_at__gte=models.F("processing_started_at"),
                ),
                name="imp_job_times",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    total_rows__gte=models.F("created_count")
                    + models.F("modified_count")
                    + models.F("unchanged_count")
                    + models.F("invalid_count")
                    + models.F("conflict_count")
                ),
                name="imp_job_processed_counts",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    total_rows__gte=models.F("committed_count")
                    + models.F("rejected_count")
                ),
                name="imp_job_resolution_counts",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"], name="imp_scope_importjob_9"
            ),
            models.UniqueConstraint(
                fields=["id", "template_version", "content_type", "organization"],
                name="imp_scope_importjob_10",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.template_version_id
            and self.template_version.status != VersionStatus.PUBLISHED
        ):
            if not self.pk or self.template_version.status == VersionStatus.DRAFT:
                raise ValidationError("New jobs require a published template version.")


class ImportCommit(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="import_commits",
    )
    import_job = models.ForeignKey(
        "ImportJob", on_delete=models.PROTECT, related_name="commits"
    )
    operation_id = models.UUIDField(default=uuid4)
    request_fingerprint = models.CharField(max_length=64, validators=[validate_digest])
    commit_type = models.CharField(max_length=32, choices=CommitType.choices)
    selected_rows = models.JSONField(
        default=list, blank=True, validators=[validate_string_list]
    )
    requested_revisions = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    status = models.CharField(
        max_length=32, choices=CommitStatus.choices, default=CommitStatus.PENDING
    )
    committed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="executed_import_commits",
    )
    requested_count = models.PositiveIntegerField(default=0)
    created_count = models.PositiveIntegerField(default=0)
    updated_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    result_data = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    error_details = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    started_at = models.DateTimeField(null=True, blank=True)
    committed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["import_job", "-created_at"], name="imp_commit_job_date_idx"
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "operation_id"],
                name="imp_commit_operation_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(request_fingerprint__regex=r"^[0-9a-f]{64}$"),
                name="imp_commit_digest",
            ),
            models.CheckConstraint(
                condition=models.Q(commit_type__in=CommitType.values),
                name="imp_commit_type",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=CommitStatus.values),
                name="imp_commit_status",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    requested_count__gte=models.F("created_count")
                    + models.F("updated_count")
                    + models.F("failed_count")
                ),
                name="imp_commit_result_count",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status=CommitStatus.COMPLETED,
                    committed_at__isnull=False,
                    started_at__isnull=False,
                    failed_count=0,
                    requested_count=models.F("created_count")
                    + models.F("updated_count"),
                )
                | (
                    ~models.Q(status=CommitStatus.COMPLETED)
                    & models.Q(
                        committed_at__isnull=True, created_count=0, updated_count=0
                    )
                ),
                name="imp_commit_completed",
            ),
            models.CheckConstraint(
                condition=models.Q(committed_at__isnull=True)
                | models.Q(committed_at__gte=models.F("started_at")),
                name="imp_commit_time_order",
            ),
            models.UniqueConstraint(
                fields=["id", "import_job", "organization"],
                name="imp_scope_importcommit_7",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.requested_count != len(self.selected_rows):
            raise ValidationError("Requested count must match resolved selection.")
        if set(self.selected_rows) != set(self.requested_revisions):
            raise ValidationError("Every selected row requires a review revision.")
        for row in self.selected_rows:
            try:
                UUID(row)
            except ValueError as exc:
                raise ValidationError("Selected rows must be UUIDs.") from exc
            revision = self.requested_revisions[row]
            if type(revision) is not int or revision < 1:
                raise ValidationError("Review revisions must be positive integers.")


class ImportRow(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="import_rows",
    )
    import_job = models.ForeignKey(
        "ImportJob", on_delete=models.PROTECT, related_name="rows"
    )
    template_version = models.ForeignKey(
        "ImportTemplateVersion", on_delete=models.PROTECT, related_name="rows"
    )
    content_type = models.ForeignKey(
        "contenttypes.ContentType", on_delete=models.PROTECT, related_name="import_rows"
    )
    row_number = models.PositiveIntegerField(default=1)
    object_id = models.PositiveBigIntegerField(null=True, blank=True)
    raw_data = models.JSONField(default=dict, blank=True, validators=[validate_object])
    cleaned_data = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    matching_data = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    existing_data = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    created_data = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    modified_data = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    validation_errors = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    applied_data = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    action = models.CharField(max_length=32, choices=RowAction.choices)
    status = models.CharField(
        max_length=32, choices=RowStatus.choices, default=RowStatus.PENDING
    )
    matching_fingerprint = models.CharField(
        max_length=64, validators=[validate_digest], blank=True, default=""
    )
    existing_fingerprint = models.CharField(
        max_length=64, validators=[validate_digest], blank=True, default=""
    )
    review_revision = models.PositiveIntegerField(default=1)
    committed_revision = models.PositiveIntegerField(null=True, blank=True)
    applied_commit = models.ForeignKey(
        "ImportCommit",
        on_delete=models.PROTECT,
        related_name="applied_rows",
        null=True,
        blank=True,
    )
    committed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default="")
    content_object = GenericForeignKey("content_type", "object_id")

    class Meta:
        indexes = [
            models.Index(
                fields=["import_job", "status", "action"],
                name="imp_row_job_status_action_idx",
            ),
            models.Index(
                fields=["organization", "content_type", "object_id"],
                name="imp_row_target_idx",
            ),
            models.Index(
                fields=["import_job", "matching_fingerprint"], name="imp_row_match_idx"
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["import_job", "row_number"], name="imp_row_number_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(row_number__gt=0), name="imp_row_number_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(review_revision__gt=0),
                name="imp_row_review_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(action__in=RowAction.values), name="imp_row_action"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=RowStatus.values), name="imp_row_status"
            ),
            models.CheckConstraint(
                condition=models.Q(matching_fingerprint="")
                | models.Q(matching_fingerprint__regex=r"^[0-9a-f]{64}$"),
                name="imp_row_match_digest",
            ),
            models.CheckConstraint(
                condition=models.Q(existing_fingerprint="")
                | models.Q(existing_fingerprint__regex=r"^[0-9a-f]{64}$"),
                name="imp_row_existing_digest",
            ),
            models.CheckConstraint(
                condition=models.Q(object_id__isnull=True) | models.Q(object_id__gt=0),
                name="imp_row_object_positive",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(action__in=[RowAction.UPDATE, RowAction.UNCHANGED])
                    | models.Q(object_id__isnull=False)
                )
                & (
                    ~models.Q(action=RowAction.CREATE)
                    | models.Q(status=RowStatus.COMMITTED)
                    | models.Q(object_id__isnull=True)
                ),
                name="imp_row_target_shape",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status=RowStatus.COMMITTED,
                    applied_commit__isnull=False,
                    committed_revision=models.F("review_revision"),
                    committed_revision__isnull=False,
                    committed_at__isnull=False,
                    object_id__isnull=False,
                    action__in=[RowAction.CREATE, RowAction.UPDATE],
                )
                | (
                    ~models.Q(status=RowStatus.COMMITTED)
                    & models.Q(
                        applied_commit__isnull=True,
                        committed_revision__isnull=True,
                        committed_at__isnull=True,
                        applied_data={},
                    )
                ),
                name="imp_row_commit_state",
            ),
            models.UniqueConstraint(
                fields=["id", "template_version", "organization"],
                name="imp_scope_importrow_10",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.action == RowAction.CREATE and (
            not self.created_data or self.modified_data
        ):
            raise ValidationError("Create row requires only created data.")
        if self.action == RowAction.UPDATE:
            if self.created_data or not self.modified_data:
                raise ValidationError("Update row requires only modified data.")
            for value in self.modified_data.values():
                if not isinstance(value, dict) or set(value) != {"old", "new"}:
                    raise ValidationError("Modified values require old and new keys.")
        if self.action == RowAction.UNCHANGED and (
            self.created_data or self.modified_data
        ):
            raise ValidationError("Unchanged rows cannot contain changes.")
        if self.status in {RowStatus.APPROVED, RowStatus.COMMITTED}:
            if (
                self.action not in {RowAction.CREATE, RowAction.UPDATE}
                or self.validation_errors
            ):
                raise ValidationError("Invalid change row.")
        if (
            self.applied_commit is not None
            and self.applied_commit.status != CommitStatus.COMPLETED
        ):
            raise ValidationError("Applied commit must be completed.")


class ImportFieldReview(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="import_field_reviews",
    )
    import_row = models.ForeignKey(
        "ImportRow", on_delete=models.PROTECT, related_name="field_reviews"
    )
    template_version = models.ForeignKey(
        "ImportTemplateVersion", on_delete=models.PROTECT, related_name="field_reviews"
    )
    template_field = models.ForeignKey(
        "ImportTemplateField", on_delete=models.PROTECT, related_name="reviews"
    )
    revision = models.PositiveIntegerField(default=1)
    original_value = models.JSONField(null=True, blank=True)
    proposed_value = models.JSONField(null=True, blank=True)
    reviewed_value = models.JSONField(null=True, blank=True)
    decision = models.CharField(
        max_length=32, choices=ReviewDecision.choices, default=ReviewDecision.PENDING
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reviewed_import_fields",
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    validation_errors = models.JSONField(
        default=dict, blank=True, validators=[validate_object]
    )
    reason = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(
                fields=["import_row", "template_field", "-revision"],
                name="imp_review_latest_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["import_row", "template_field", "revision"],
                name="imp_review_revision_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(revision__gt=0), name="imp_review_revision_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(decision__in=ReviewDecision.values),
                name="imp_review_decision",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    decision=ReviewDecision.PENDING,
                    reviewed_by__isnull=True,
                    reviewed_at__isnull=True,
                )
                | (
                    ~models.Q(decision=ReviewDecision.PENDING)
                    & models.Q(reviewed_by__isnull=False, reviewed_at__isnull=False)
                ),
                name="imp_review_decision_actor",
            ),
            models.CheckConstraint(
                condition=~models.Q(decision=ReviewDecision.APPROVED)
                | models.Q(validation_errors={}),
                name="imp_review_approved_valid",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.import_row_id and self.revision > self.import_row.review_revision:
            raise ValidationError("Field revision cannot exceed row review revision.")
