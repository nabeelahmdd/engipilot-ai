from django.db import models


class LocationType(models.TextChoices):
    STORAGE = "storage", "Storage"
    SALES = "sales", "Sales"
    QUARANTINE = "quarantine", "Quarantine"
    DAMAGED = "damaged", "Damaged"
    TRANSIT = "transit", "Transit"


class LotStatus(models.TextChoices):
    AVAILABLE = "available", "Available"
    QUARANTINED = "quarantined", "Quarantined"
    RECALLED = "recalled", "Recalled"


class SerialStatus(models.TextChoices):
    AVAILABLE = "available", "Available"
    QUARANTINED = "quarantined", "Quarantined"
    DAMAGED = "damaged", "Damaged"
    IN_TRANSIT = "in_transit", "In transit"
    SOLD = "sold", "Sold"
    DISPOSED = "disposed", "Disposed"
    RETURNED_TO_SUPPLIER = "returned_to_supplier", "Returned to supplier"


class MovementType(models.TextChoices):
    OPENING = "opening", "Opening"
    RECEIPT = "receipt", "Receipt"
    SALE = "sale", "Sale"
    SALE_RETURN = "sale_return", "Sale return"
    PURCHASE_RETURN = "purchase_return", "Purchase return"
    ADJUSTMENT_IN = "adjustment_in", "Adjustment in"
    ADJUSTMENT_OUT = "adjustment_out", "Adjustment out"
    TRANSFER_IN = "transfer_in", "Transfer in"
    TRANSFER_OUT = "transfer_out", "Transfer out"
    DISPOSAL = "disposal", "Disposal"


class AdjustmentStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    POSTED = "posted", "Posted"
    CANCELLED = "cancelled", "Cancelled"


class AdjustmentReason(models.TextChoices):
    OPENING = "opening", "Opening"
    DAMAGE = "damage", "Damage"
    THEFT = "theft", "Theft"
    MISSING = "missing", "Missing"
    COUNT = "count", "Count"
    CORRECTION = "correction", "Correction"
    DISPOSAL = "disposal", "Disposal"
    OTHER = "other", "Other"


class TransferStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    DISPATCHED = "dispatched", "Dispatched"
    RECEIVED = "received", "Received"
    CANCELLED = "cancelled", "Cancelled"


class CountStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    COUNTING = "counting", "Counting"
    COMPLETED = "completed", "Completed"
    RECONCILED = "reconciled", "Reconciled"
    CANCELLED = "cancelled", "Cancelled"
