"""Industry-independent, organization-scoped catalog schema."""

from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, RegexValidator
from django.db import models
from django.db.models.functions import Lower

from modules.catalog.choices import (
    AttributeType,
    IdentifierType,
    ProductStatus,
    ProductType,
    TrackingMode,
    UnitDimension,
)
from modules.catalog.validators import validate_gtin
from modules.core.models import ArchivableModel, AuditedModel


class Category(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_categories",
    )
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, related_name="children", null=True, blank=True
    )
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=100)
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="cat_category_id_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "parent", "slug"],
                name="cat_category_sibling_slug",
                nulls_distinct=False,
            ),
            models.UniqueConstraint(
                Lower("name"),
                models.F("organization"),
                models.F("parent"),
                name="cat_category_sibling_name",
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=models.Q(slug__regex=r"^[a-z0-9][a-z0-9_-]*$"),
                name="cat_category_slug_canonical",
            ),
            models.CheckConstraint(
                condition=~models.Q(parent_id=models.F("id")),
                name="cat_category_not_self",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        seen = {self.pk} if self.pk else set()
        parent_id = self.parent_id
        depth = 0
        while parent_id is not None:
            if parent_id in seen or depth >= 32:
                raise ValidationError({"parent": "Invalid category hierarchy."})
            seen.add(parent_id)
            parent = (
                Category.objects.filter(
                    pk=parent_id, organization_id=self.organization_id
                )
                .values("parent_id")
                .first()
            )
            if parent is None:
                raise ValidationError({"parent": "Category tenant mismatch."})
            parent_id = parent["parent_id"]
            depth += 1

    def __str__(self) -> str:
        return self.name


class Brand(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_brands",
    )
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=100)
    description = models.TextField(blank=True, default="")
    website = models.URLField(max_length=500, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="cat_brand_id_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "slug"], name="cat_brand_slug_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(slug__regex=r"^[a-z0-9][a-z0-9_-]*$"),
                name="cat_brand_slug_canonical",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class UnitOfMeasure(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_units",
    )
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    name = models.CharField(max_length=100)
    dimension = models.CharField(max_length=16, choices=UnitDimension.choices)
    decimal_precision = models.PositiveSmallIntegerField(
        default=0, validators=[MaxValueValidator(6)]
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="cat_unit_id_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "code"], name="cat_unit_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="cat_unit_code_canonical",
            ),
            models.CheckConstraint(
                condition=models.Q(dimension__in=UnitDimension.values),
                name="cat_unit_dimension_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(decimal_precision__lte=6),
                name="cat_unit_precision_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Product(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_products",
    )
    category = models.ForeignKey(
        "Category", on_delete=models.PROTECT, related_name="products"
    )
    brand = models.ForeignKey(
        "Brand",
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=255)
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16, choices=ProductStatus.choices, default=ProductStatus.DRAFT
    )
    product_type = models.CharField(
        max_length=16, choices=ProductType.choices, default=ProductType.PHYSICAL
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="cat_product_id_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "code"], name="cat_product_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="cat_product_code_canonical",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ProductStatus.values),
                name="cat_product_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(product_type__in=ProductType.values),
                name="cat_product_type_valid",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.status == ProductStatus.ACTIVE:
            if (
                not self.pk
                or not ProductVariant.objects.filter(
                    product_id=self.pk, is_active=True, is_default=True
                ).exists()
            ):
                raise ValidationError({"status": "An active default SKU is required."})
            self.validate_activation_attributes()

    def validate_activation_attributes(self) -> None:
        """Check catalog completeness; write services must repeat under a lock."""
        configured = CategoryAttribute.objects.filter(category_id=self.category_id)
        required_product = set(
            configured.filter(is_required=True, is_variant_axis=False).values_list(
                "attribute_id", flat=True
            )
        )
        product_attributes = set(
            ProductAttributeValue.objects.filter(product_id=self.pk).values_list(
                "attribute_id", flat=True
            )
        )
        if required_product - product_attributes:
            raise ValidationError(
                {"status": "Required product attributes are missing."}
            )
        axes = set(
            configured.filter(is_variant_axis=True).values_list(
                "attribute_id", flat=True
            )
        )
        required_axes = set(
            configured.filter(is_required=True, is_variant_axis=True).values_list(
                "attribute_id", flat=True
            )
        )
        seen: set[tuple[tuple[Any, ...], ...]] = set()
        variants = ProductVariant.objects.filter(product_id=self.pk, is_active=True)
        for variant in variants:
            rows = list(
                VariantAttributeValue.objects.filter(
                    variant_id=variant.pk, attribute_id__in=axes
                )
                .order_by("attribute_id")
                .values_list(
                    "attribute_id",
                    "text_value",
                    "integer_value",
                    "decimal_value",
                    "boolean_value",
                    "date_value",
                    "option_id",
                )
            )
            if required_axes - {row[0] for row in rows}:
                raise ValidationError(
                    {"status": "Required variant attributes are missing."}
                )
            if axes:
                signature = tuple(rows)
                if signature in seen:
                    raise ValidationError(
                        {"status": "Duplicate variant attribute combination."}
                    )
                seen.add(signature)

    def __str__(self) -> str:
        return self.name


class ProductVariant(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_variants",
    )
    product = models.ForeignKey(
        "Product", on_delete=models.PROTECT, related_name="variants"
    )
    sku = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    name = models.CharField(max_length=255, blank=True, default="")
    base_unit = models.ForeignKey(
        "UnitOfMeasure", on_delete=models.PROTECT, related_name="variants"
    )
    tracking_mode = models.CharField(
        max_length=16, choices=TrackingMode.choices, default=TrackingMode.QUANTITY
    )
    quantity_precision = models.PositiveSmallIntegerField(
        default=0, validators=[MaxValueValidator(6)]
    )
    selling_price = models.DecimalField(max_digits=20, decimal_places=4, default=0)
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="cat_variant_id_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "sku"], name="cat_variant_sku_unique"
            ),
            models.UniqueConstraint(
                fields=["product"],
                name="cat_variant_one_default",
                condition=models.Q(is_default=True),
            ),
            models.CheckConstraint(
                condition=models.Q(sku__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="cat_variant_sku_canonical",
            ),
            models.CheckConstraint(
                condition=models.Q(tracking_mode__in=TrackingMode.values),
                name="cat_variant_tracking_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity_precision__lte=6),
                name="cat_variant_precision_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(selling_price__gte=0),
                name="cat_variant_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=~models.Q(tracking_mode=TrackingMode.SERIAL)
                | models.Q(quantity_precision=0),
                name="cat_serial_whole_units",
            ),
            models.CheckConstraint(
                condition=models.Q(is_default=False) | models.Q(is_active=True),
                name="cat_default_variant_active",
            ),
            models.UniqueConstraint(
                fields=["id", "product", "organization"],
                name="cat_variant_id_product_org",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.base_unit_id
            and self.quantity_precision > self.base_unit.decimal_precision
        ):
            raise ValidationError(
                {"quantity_precision": "Exceeds base unit precision."}
            )
        if self.product_id:
            service = self.product.product_type == ProductType.SERVICE
            if service != (self.tracking_mode == TrackingMode.NONE):
                raise ValidationError(
                    {"tracking_mode": "Tracking must match product type."}
                )
        if self.tracking_mode == TrackingMode.SERIAL and self.base_unit_id:
            if self.base_unit.dimension != UnitDimension.COUNT:
                raise ValidationError(
                    {"base_unit": "Serial tracking requires count units."}
                )

    def __str__(self) -> str:
        return self.name


class ProductPackaging(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_packaging",
    )
    variant = models.ForeignKey(
        "ProductVariant", on_delete=models.PROTECT, related_name="packaging"
    )
    name = models.CharField(max_length=100)
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    conversion_factor = models.DecimalField(max_digits=20, decimal_places=6)
    is_purchasable = models.BooleanField(default=True)
    is_sellable = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="cat_packaging_id_org"
            ),
            models.UniqueConstraint(
                fields=["id", "variant", "organization"],
                name="cat_packaging_id_variant_org",
            ),
            models.UniqueConstraint(
                fields=["variant", "code"], name="cat_packaging_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="cat_packaging_code_canonical",
            ),
            models.CheckConstraint(
                condition=models.Q(conversion_factor__gt=0),
                name="cat_packaging_factor_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(is_purchasable=True) | models.Q(is_sellable=True),
                name="cat_packaging_purpose",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id and self.conversion_factor is not None:
            quantum = Decimal(1).scaleb(-self.variant.quantity_precision)
            if self.conversion_factor % quantum:
                raise ValidationError(
                    {"conversion_factor": "Exceeds SKU quantity precision."}
                )

    def __str__(self) -> str:
        return self.name


class ProductIdentifier(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_identifiers",
    )
    variant = models.ForeignKey(
        "ProductVariant", on_delete=models.PROTECT, related_name="identifiers"
    )
    packaging = models.ForeignKey(
        "ProductPackaging",
        on_delete=models.PROTECT,
        related_name="identifiers",
        null=True,
        blank=True,
    )
    identifier_type = models.CharField(max_length=24, choices=IdentifierType.choices)
    value = models.CharField(max_length=255)
    normalized_value = models.CharField(max_length=255, blank=True, editable=False)
    namespace = models.CharField(max_length=100, blank=True, default="")
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(identifier_type__in=IdentifierType.values),
                name="cat_identifier_type_valid",
            ),
            models.UniqueConstraint(
                fields=["organization", "normalized_value"],
                name="cat_identifier_scanner_unique",
                condition=models.Q(
                    identifier_type__in=["ean13", "upc", "gtin", "internal"]
                ),
            ),
            models.UniqueConstraint(
                fields=[
                    "organization",
                    "identifier_type",
                    "namespace",
                    "normalized_value",
                ],
                name="cat_identifier_context_unique",
                condition=models.Q(
                    identifier_type__in=["manufacturer_part", "supplier_code"]
                ),
            ),
            models.UniqueConstraint(
                fields=["variant"],
                name="cat_identifier_primary_unique",
                condition=models.Q(is_primary=True),
            ),
            models.CheckConstraint(
                condition=~models.Q(value="") & ~models.Q(normalized_value=""),
                name="cat_identifier_nonempty",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(
                        identifier_type__in=["manufacturer_part", "supplier_code"]
                    )
                    & models.Q(namespace="")
                )
                | (
                    models.Q(identifier_type__in=["manufacturer_part", "supplier_code"])
                    & ~models.Q(namespace="")
                ),
                name="cat_identifier_context_required",
            ),
        ]

    def normalize(self) -> None:
        value = self.value.strip()
        self.value = value
        self.namespace = self.namespace.strip().upper()
        if self.identifier_type in {
            IdentifierType.EAN13,
            IdentifierType.UPC,
            IdentifierType.GTIN,
        }:
            validate_gtin(value)
            if self.identifier_type == IdentifierType.EAN13 and len(value) != 13:
                raise ValidationError({"value": "EAN-13 requires 13 digits."})
            if self.identifier_type == IdentifierType.UPC and len(value) != 12:
                raise ValidationError({"value": "UPC-A requires 12 digits."})
            self.normalized_value = value.zfill(14)
        else:
            self.normalized_value = value.upper()
            if (
                self.identifier_type == IdentifierType.INTERNAL
                and value.isascii()
                and value.isdigit()
            ):
                if len(value) in {8, 12, 13, 14}:
                    self.normalized_value = value.zfill(14)

    def clean(self) -> None:
        super().clean()
        self.normalize()
        if self.packaging is not None and self.packaging.variant_id != self.variant_id:
            raise ValidationError({"packaging": "Packaging must belong to the SKU."})

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.normalize()
        fields = kwargs.get("update_fields")
        if fields is not None:
            kwargs["update_fields"] = set(fields) | {
                "value",
                "normalized_value",
                "namespace",
            }
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return str(self.uuid)


class ProductImage(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_images",
    )
    product = models.ForeignKey(
        "Product", on_delete=models.PROTECT, related_name="images"
    )
    variant = models.ForeignKey(
        "ProductVariant",
        on_delete=models.PROTECT,
        related_name="images",
        null=True,
        blank=True,
    )
    storage_key = models.CharField(max_length=500)
    alt_text = models.CharField(max_length=255, blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "storage_key"], name="cat_image_key_unique"
            ),
            models.UniqueConstraint(
                fields=["product", "variant"],
                name="cat_image_primary_unique",
                condition=models.Q(is_primary=True),
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=~models.Q(storage_key=""), name="cat_image_key_nonempty"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant is not None and self.variant.product_id != self.product_id:
            raise ValidationError({"variant": "Variant must belong to the product."})

    def __str__(self) -> str:
        return str(self.uuid)


class AttributeDefinition(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_attributes",
    )
    name = models.CharField(max_length=100)
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    data_type = models.CharField(max_length=16, choices=AttributeType.choices)
    unit = models.ForeignKey(
        "UnitOfMeasure",
        on_delete=models.PROTECT,
        related_name="attributes",
        null=True,
        blank=True,
    )
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="cat_attribute_id_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "code"], name="cat_attribute_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="cat_attribute_code_canonical",
            ),
            models.CheckConstraint(
                condition=models.Q(data_type__in=AttributeType.values),
                name="cat_attribute_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(unit__isnull=True)
                | models.Q(data_type__in=["integer", "decimal"]),
                name="cat_attribute_unit_type",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class AttributeOption(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_attribute_options",
    )
    attribute = models.ForeignKey(
        "AttributeDefinition", on_delete=models.PROTECT, related_name="options"
    )
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    label = models.CharField(max_length=255)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="cat_option_id_org"
            ),
            models.UniqueConstraint(
                fields=["id", "attribute", "organization"],
                name="cat_option_id_attr_org",
            ),
            models.UniqueConstraint(
                fields=["attribute", "code"], name="cat_option_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="cat_option_code_canonical",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.attribute_id and self.attribute.data_type != AttributeType.CHOICE:
            raise ValidationError({"attribute": "Options require a choice attribute."})

    def __str__(self) -> str:
        return self.label


class CategoryAttribute(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_category_attributes",
    )
    category = models.ForeignKey(
        "Category", on_delete=models.PROTECT, related_name="attribute_links"
    )
    attribute = models.ForeignKey(
        "AttributeDefinition", on_delete=models.PROTECT, related_name="category_links"
    )
    is_required = models.BooleanField(default=False)
    is_filterable = models.BooleanField(default=False)
    is_variant_axis = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["category", "attribute"], name="cat_category_attribute_unique"
            ),
        ]

    def __str__(self) -> str:
        return str(self.uuid)


class StoreAssortment(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_store_assortments",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="catalog_assortments",
    )
    variant = models.ForeignKey(
        "ProductVariant", on_delete=models.PROTECT, related_name="store_assortments"
    )
    selling_price_override = models.DecimalField(
        max_digits=20, decimal_places=4, null=True, blank=True
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["store", "variant"], name="cat_store_variant_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(selling_price_override__isnull=True)
                | models.Q(selling_price_override__gte=0),
                name="cat_store_price_nonnegative",
            ),
        ]

    def __str__(self) -> str:
        return str(self.uuid)


class ProductAttributeValue(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_product_values",
    )
    product = models.ForeignKey(
        "Product", on_delete=models.PROTECT, related_name="attribute_values"
    )
    attribute = models.ForeignKey(
        "AttributeDefinition", on_delete=models.PROTECT, related_name="product_values"
    )
    text_value = models.TextField(null=True, blank=True)
    integer_value = models.BigIntegerField(null=True, blank=True)
    decimal_value = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    boolean_value = models.BooleanField(null=True, blank=True)
    date_value = models.DateField(null=True, blank=True)
    option = models.ForeignKey(
        "AttributeOption",
        on_delete=models.PROTECT,
        related_name="product_values",
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "attribute"], name="cat_product_attribute_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    text_value__isnull=False,
                    integer_value__isnull=True,
                    decimal_value__isnull=True,
                    boolean_value__isnull=True,
                    date_value__isnull=True,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=False,
                    decimal_value__isnull=True,
                    boolean_value__isnull=True,
                    date_value__isnull=True,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=True,
                    decimal_value__isnull=False,
                    boolean_value__isnull=True,
                    date_value__isnull=True,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=True,
                    decimal_value__isnull=True,
                    boolean_value__isnull=False,
                    date_value__isnull=True,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=True,
                    decimal_value__isnull=True,
                    boolean_value__isnull=True,
                    date_value__isnull=False,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=True,
                    decimal_value__isnull=True,
                    boolean_value__isnull=True,
                    date_value__isnull=True,
                    option__isnull=False,
                ),
                name="cat_product_value_one",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.attribute_id or not self.product_id:
            return
        category_id = self.product.category_id
        if not CategoryAttribute.objects.filter(
            category_id=category_id,
            attribute_id=self.attribute_id,
            is_variant_axis=False,
        ).exists():
            raise ValidationError(
                {"attribute": "Attribute is not configured for this scope."}
            )
        validate_attribute_value(
            self.attribute,
            {
                "text": self.text_value,
                "integer": self.integer_value,
                "decimal": self.decimal_value,
                "boolean": self.boolean_value,
                "date": self.date_value,
                "choice": self.option_id,
            },
        )
        if self.option is not None and self.option.attribute_id != self.attribute_id:
            raise ValidationError({"option": "Option belongs to another attribute."})

    def __str__(self) -> str:
        return str(self.uuid)


class VariantAttributeValue(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="catalog_variant_values",
    )
    variant = models.ForeignKey(
        "ProductVariant", on_delete=models.PROTECT, related_name="attribute_values"
    )
    attribute = models.ForeignKey(
        "AttributeDefinition", on_delete=models.PROTECT, related_name="variant_values"
    )
    text_value = models.TextField(null=True, blank=True)
    integer_value = models.BigIntegerField(null=True, blank=True)
    decimal_value = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    boolean_value = models.BooleanField(null=True, blank=True)
    date_value = models.DateField(null=True, blank=True)
    option = models.ForeignKey(
        "AttributeOption",
        on_delete=models.PROTECT,
        related_name="variant_values",
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["variant", "attribute"], name="cat_variant_attribute_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    text_value__isnull=False,
                    integer_value__isnull=True,
                    decimal_value__isnull=True,
                    boolean_value__isnull=True,
                    date_value__isnull=True,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=False,
                    decimal_value__isnull=True,
                    boolean_value__isnull=True,
                    date_value__isnull=True,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=True,
                    decimal_value__isnull=False,
                    boolean_value__isnull=True,
                    date_value__isnull=True,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=True,
                    decimal_value__isnull=True,
                    boolean_value__isnull=False,
                    date_value__isnull=True,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=True,
                    decimal_value__isnull=True,
                    boolean_value__isnull=True,
                    date_value__isnull=False,
                    option__isnull=True,
                )
                | models.Q(
                    text_value__isnull=True,
                    integer_value__isnull=True,
                    decimal_value__isnull=True,
                    boolean_value__isnull=True,
                    date_value__isnull=True,
                    option__isnull=False,
                ),
                name="cat_variant_value_one",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.attribute_id or not self.variant_id:
            return
        category_id = self.variant.product.category_id
        if not CategoryAttribute.objects.filter(
            category_id=category_id,
            attribute_id=self.attribute_id,
            is_variant_axis=True,
        ).exists():
            raise ValidationError(
                {"attribute": "Attribute is not configured for this scope."}
            )
        validate_attribute_value(
            self.attribute,
            {
                "text": self.text_value,
                "integer": self.integer_value,
                "decimal": self.decimal_value,
                "boolean": self.boolean_value,
                "date": self.date_value,
                "choice": self.option_id,
            },
        )
        if self.option is not None and self.option.attribute_id != self.attribute_id:
            raise ValidationError({"option": "Option belongs to another attribute."})

    def __str__(self) -> str:
        return str(self.uuid)


def validate_attribute_value(
    attribute: AttributeDefinition, values: dict[str, Any]
) -> None:
    if (
        values.get(attribute.data_type) is None
        or sum(value is not None for value in values.values()) != 1
    ):
        raise ValidationError(
            "Exactly one value matching the attribute type is required."
        )
    if attribute.data_type == AttributeType.TEXT and not str(values["text"]).strip():
        raise ValidationError("Text attribute must not be blank.")
