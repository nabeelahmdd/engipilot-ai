from django.db import models


class ImportScope(models.TextChoices):
    ORGANIZATION = "organization", "Organization"
    STORE = "store", "Store"


class VersionStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    RETIRED = "retired", "Retired"


class ImportMode(models.TextChoices):
    CREATE = "create", "Create"
    UPDATE = "update", "Update"
    UPSERT = "upsert", "Upsert"


class DataType(models.TextChoices):
    TEXT = "text", "Text"
    INTEGER = "integer", "Integer"
    DECIMAL = "decimal", "Decimal"
    BOOLEAN = "boolean", "Boolean"
    DATE = "date", "Date"
    DATETIME = "datetime", "Datetime"
    CHOICE = "choice", "Choice"
    RELATION = "relation", "Relation"
    JSON = "json", "Json"


class BlankPolicy(models.TextChoices):
    SKIP = "skip", "Skip"
    EMPTY_STRING = "empty_string", "Empty string"
    NULL = "null", "Null"
    DEFAULT = "default", "Default"
    ERROR = "error", "Error"


class FileType(models.TextChoices):
    CSV = "csv", "Csv"
    XLSX = "xlsx", "Xlsx"
    PDF = "pdf", "Pdf"
    IMAGE = "image", "Image"


class JobStatus(models.TextChoices):
    UPLOADED = "uploaded", "Uploaded"
    PROCESSING = "processing", "Processing"
    READY = "ready", "Ready"
    PARTIALLY_COMMITTED = "partially_committed", "Partially committed"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"


class RowAction(models.TextChoices):
    CREATE = "create", "Create"
    UPDATE = "update", "Update"
    UNCHANGED = "unchanged", "Unchanged"
    INVALID = "invalid", "Invalid"
    CONFLICT = "conflict", "Conflict"


class RowStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    COMMITTED = "committed", "Committed"
    INVALID = "invalid", "Invalid"
    CONFLICT = "conflict", "Conflict"
    UNCHANGED = "unchanged", "Unchanged"


class ReviewDecision(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class CommitType(models.TextChoices):
    ALL_APPROVED = "all_approved", "All approved"
    SELECTED = "selected", "Selected"


class CommitStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
