from django.db import models


class ProductStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ACTIVE = "active", "Active"
    INACTIVE = "inactive", "Inactive"


class ProductType(models.TextChoices):
    PHYSICAL = "physical", "Physical"
    SERVICE = "service", "Service"


class TrackingMode(models.TextChoices):
    QUANTITY = "quantity", "Quantity"
    LOT = "lot", "Lot"
    SERIAL = "serial", "Serial"
    NONE = "none", "None"


class UnitDimension(models.TextChoices):
    COUNT = "count", "Count"
    MASS = "mass", "Mass"
    VOLUME = "volume", "Volume"
    LENGTH = "length", "Length"
    AREA = "area", "Area"
    TIME = "time", "Time"
    OTHER = "other", "Other"


class IdentifierType(models.TextChoices):
    EAN13 = "ean13", "Ean13"
    UPC = "upc", "Upc"
    GTIN = "gtin", "Gtin"
    INTERNAL = "internal", "Internal"
    MANUFACTURER_PART = "manufacturer_part", "Manufacturer part"
    SUPPLIER_CODE = "supplier_code", "Supplier code"


class AttributeType(models.TextChoices):
    TEXT = "text", "Text"
    INTEGER = "integer", "Integer"
    DECIMAL = "decimal", "Decimal"
    BOOLEAN = "boolean", "Boolean"
    DATE = "date", "Date"
    CHOICE = "choice", "Choice"
