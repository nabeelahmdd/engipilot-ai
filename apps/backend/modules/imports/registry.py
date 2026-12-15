"""Default-deny metadata registry. No generic business writes or queries."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import models


@dataclass(frozen=True)
class TargetSpec:
    scope: str
    matching_fields: tuple[str, ...]
    required_on_create: frozenset[str]
    fields: frozenset[str]
    read_permission: str
    create_permission: str
    update_permission: str
    relations: tuple[tuple[str, tuple[str, ...]], ...] = ()
    create_only: frozenset[str] = frozenset()
    sensitive_fields: tuple[tuple[str, str], ...] = ()


def spec(
    matching: str,
    required: str,
    allowed: str,
    permissions: tuple[str, str, str],
    *,
    scope: str = "organization",
    relations: tuple[tuple[str, tuple[str, ...]], ...] = (),
    create_only: str = "",
    sensitive: tuple[tuple[str, str], ...] = (),
) -> TargetSpec:
    return TargetSpec(
        scope,
        tuple(matching.split()),
        frozenset(required.split()),
        frozenset(allowed.split()),
        *permissions,
        relations,
        frozenset(create_only.split()),
        sensitive,
    )


CATALOG = ("catalog.read", "catalog.create", "catalog.update")
SUPPLIER = ("supplier.read", "supplier.manage", "supplier.manage")
CUSTOMER = ("customer.read", "customer.create", "customer.manage")
IMPORT_REGISTRY = MappingProxyType(
    {
        "catalog.product": spec(
            "code",
            "code category name",
            "code category brand name description product_type",
            CATALOG,
            relations=(("category", ("uuid",)), ("brand", ("slug",))),
            create_only="product_type",
        ),
        "catalog.productvariant": spec(
            "sku",
            "sku product base_unit",
            "sku product base_unit name selling_price tracking_mode "
            "quantity_precision is_active",
            CATALOG,
            relations=(("product", ("code",)), ("base_unit", ("code",))),
            create_only="product base_unit tracking_mode quantity_precision",
            sensitive=(("selling_price", "pricing.manage"),),
        ),
        "catalog.category": spec(
            "parent slug",
            "slug name",
            "parent slug name description is_active sort_order",
            CATALOG,
            relations=(("parent", ("uuid",)),),
        ),
        "catalog.brand": spec(
            "slug",
            "slug name",
            "slug name description website is_active",
            CATALOG,
        ),
        "catalog.unitofmeasure": spec(
            "code",
            "code name dimension",
            "code name dimension decimal_precision is_active",
            CATALOG,
            create_only="dimension decimal_precision",
        ),
        "catalog.storeassortment": spec(
            "store variant",
            "store variant",
            "store variant selling_price_override is_active",
            ("assortment.read", "assortment.manage", "assortment.manage"),
            scope="store",
            relations=(("store", ("code",)), ("variant", ("sku",))),
            sensitive=(("selling_price_override", "pricing.manage"),),
        ),
        "purchases.supplier": spec(
            "code",
            "code name country_code currency_code",
            "code name legal_name contact_person email mobile website "
            "tax_registration_number "
            "address_line_1 address_line_2 city state postal_code "
            "country_code currency_code "
            "payment_terms_days is_active notes",
            SUPPLIER,
            sensitive=(("payment_terms_days", "supplier.manage"),),
        ),
        "purchases.supplierproduct": spec(
            "supplier supplier_product_code",
            "supplier supplier_product_code variant currency_code",
            "supplier supplier_product_code variant packaging last_purchase_price "
            "currency_code "
            "lead_time_days minimum_order_quantity is_preferred is_active",
            SUPPLIER,
            relations=(
                ("supplier", ("code",)),
                ("variant", ("sku",)),
                ("packaging", ("uuid",)),
            ),
            create_only="variant packaging",
            sensitive=(("last_purchase_price", "purchase.cost_read"),),
        ),
        "sales.customer": spec(
            "code",
            "code name country_code",
            "code name email mobile tax_registration_number address_line_1 "
            "address_line_2 "
            "city state postal_code country_code is_active notes",
            CUSTOMER,
        ),
    }
)


def get_target(key: str) -> TargetSpec:
    try:
        return IMPORT_REGISTRY[key]
    except KeyError as exc:
        raise ValidationError("Target model is not registered for imports.") from exc


def field_metadata(key: str, name: str) -> dict[str, Any]:
    target = get_target(key)
    if name not in target.fields:
        raise ValidationError("Field is not registered for imports.")
    model = apps.get_model(key)
    field = model._meta.get_field(name)
    if not isinstance(field, models.Field) or not field.concrete or field.many_to_many:
        raise ValidationError("Only registered concrete fields are supported.")
    if field.is_relation:
        kind = "relation"
    elif field.choices:
        kind = "choice"
    elif isinstance(field, models.BooleanField):
        kind = "boolean"
    elif isinstance(field, models.DecimalField):
        kind = "decimal"
    elif isinstance(field, models.IntegerField):
        kind = "integer"
    elif isinstance(field, models.DateTimeField):
        kind = "datetime"
    elif isinstance(field, models.DateField):
        kind = "date"
    elif isinstance(field, models.JSONField):
        kind = "json"
    else:
        kind = "text"
    return {
        "data_type": kind,
        "allow_null": field.null,
        "matching": name in target.matching_fields,
        "required_on_create": name in target.required_on_create,
        "allow_update": name not in target.matching_fields
        and name not in target.create_only,
        "relation_lookup_fields": list(dict(target.relations).get(name, ())),
        "permission": dict(target.sensitive_fields).get(name),
    }
