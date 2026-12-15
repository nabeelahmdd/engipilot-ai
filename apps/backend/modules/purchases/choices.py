from django.db import models


class OrderStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    APPROVED = "approved", "Approved"
    ORDERED = "ordered", "Ordered"
    PARTIALLY_RECEIVED = "partially_received", "Partially received"
    RECEIVED = "received", "Received"
    CLOSED = "closed", "Closed"
    CANCELLED = "cancelled", "Cancelled"


class DocumentStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    POSTED = "posted", "Posted"
    CANCELLED = "cancelled", "Cancelled"


class ExpenseType(models.TextChoices):
    FREIGHT = "freight", "Freight"
    INSURANCE = "insurance", "Insurance"
    CUSTOMS = "customs", "Customs"
    HANDLING = "handling", "Handling"
    NONRECOVERABLE_TAX = "nonrecoverable_tax", "Nonrecoverable tax"
    OTHER = "other", "Other"


class AllocationMethod(models.TextChoices):
    QUANTITY = "quantity", "Quantity"
    VALUE = "value", "Value"
    WEIGHT = "weight", "Weight"
    MANUAL = "manual", "Manual"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Cash"
    BANK_TRANSFER = "bank_transfer", "Bank transfer"
    CARD = "card", "Card"
    UPI = "upi", "Upi"
    CHEQUE = "cheque", "Cheque"
    OTHER = "other", "Other"
