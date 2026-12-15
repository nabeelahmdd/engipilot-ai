from django.db import models


class MovementClass(models.TextChoices):
    UNKNOWN = "unknown", "Unknown"
    FAST = "fast", "Fast"
    NORMAL = "normal", "Normal"
    SLOW = "slow", "Slow"
    DEAD = "dead", "Dead"


class InsightKind(models.TextChoices):
    FAST_MOVING = "fast_moving", "Fast moving"
    SLOW_MOVING = "slow_moving", "Slow moving"
    DEAD_STOCK = "dead_stock", "Dead stock"
    STOCKOUT = "stockout", "Stockout"
    REPLENISHMENT = "replenishment", "Replenishment"
    EXPIRING = "expiring", "Expiring"
    EXPIRED = "expired", "Expired"
    SUPPLIER_DELAY = "supplier_delay", "Supplier delay"
    MARGIN_ALERT = "margin_alert", "Margin alert"


class InsightSeverity(models.TextChoices):
    INFO = "info", "Info"
    WARNING = "warning", "Warning"
    CRITICAL = "critical", "Critical"


class InsightStatus(models.TextChoices):
    OPEN = "open", "Open"
    ACKNOWLEDGED = "acknowledged", "Acknowledged"
    RESOLVED = "resolved", "Resolved"
    DISMISSED = "dismissed", "Dismissed"
