# PLT-004 — Universal catalog schema

One catalog app, fourteen models; no industry-specific tables. All records
are organization scoped. Category/brand/product/variant codes are stable;
category root and sibling names are case-insensitive and slugs are unique
within the sibling scope. Codes/SKUs use uppercase ASCII and are tenant-local.
Category clean checks ancestors and a maximum depth of 32; a future locked
write service must prevent concurrent cycle creation. All foreign keys
protect business records; additional PostgreSQL composite foreign keys
enforce organization equality and same-parent packaging, image and choice
relationships even when ordinary ORM validation is bypassed.

Product activation clean requires one active default SKU, required category
attributes and distinct configured variant-axis combinations. Partial uniqueness
allows at most one default. Future transactional activation must repeat these
checks under a lock and validate archive states and concurrent SKU limits. Do not claim activation enforcement on raw ORM saves.
Services are non-stock; physical SKU tracking is quantity, lot or serial.
Serial quantity precision is zero; clean requires count units. Units are
tenant-defined and allow 0–6 decimal places. Packaging factors are decimal,
positive and relative to SKU base units; clean validates SKU precision.
Prices are decimal in the organization's default currency (four fractional
places); store override null uses SKU price. Cost, rounding, currency changes,
tax and price history are handled in subsequent transactional modules.

Identifiers retain raw string/leading zeroes. GTIN validates checksum and
canonicalizes to 14 digits; equivalent UPC/EAN/GTIN share a scanner namespace
with internal codes. Contextual manufacturer/supplier references require a
namespace string; future services bind it to verified brand/supplier identity.
Identifier save normalizes; bulk writes must use authorized validated import
services. Primary identifier is unique per SKU. Image storage keys refer to
private object storage; uploads and authorization are deferred.

Attribute values are typed with exactly one non-null value, including False
and zero. Model clean checks type, configured category and product/variant
scope; option foreign keys enforce matching attribute. Definitions can
carry optional numeric units. Activation checks required attribute presence and variant-axis uniqueness;
concurrent definition changes remain future transactional service rules. Product images can target a product
or its variant and have one primary per target.

Only owners and org admins receive organization-wide catalog/pricing writes.
Store managers receive assortment management, not organization-wide product
or pricing writes; store staff have catalog/assortment read grants. Runtime
permissions and entitlement enforcement remain deferred. No real catalog
data is seeded, no proprietary legacy code copied, no FastAPI or React
behavior changes. No stock, purchases, sales, file uploads or APIs.
