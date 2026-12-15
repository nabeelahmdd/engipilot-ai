# PLT-008A — Generic data import foundation

Seven models in one imports application. Nine explicitly registered targets:
Product, ProductVariant, Category, Brand, UnitOfMeasure, StoreAssortment,
Supplier, SupplierProduct and Customer. Registry is immutable at runtime,
default deny, and uses Django metadata only for registered concrete fields.
System fields, credentials, permissions, billing and direct stock or posted
transaction writes are excluded. Product activation and default-variant
assignment are excluded from generic import; domain workflows own them.
Existing identity, SKU, tracking and base-unit changes are restricted.
Category parent and slug form a composite matching key; parent and packaging
resolvers use public UUIDs, not arbitrary database IDs. Store assortment is
store scoped; future services inject and verify the authorized store.

Template versions freeze source configuration, matching fields and field
rules. Publication model validation verifies registered matching keys,
required creation fields, allowed types and relation resolvers. Future
publication service computes the schema fingerprint, validates defaults
and full rules, and enforces immutable published versions and fields.
No arbitrary code execution, user-defined ORM filters or arbitrary regex.
CSV generation, parsing, normalization, relation resolution and actual
business-domain writes remain service work. Missing, blank and null must
be distinguished; JSON decimals are canonical strings.

Jobs bind source metadata to a template version, tenant and content type.
Row raw/cleaned/existing/created/modified data are separate. Modified data
contains old/new pairs. GenericForeignKey is descriptive only: never follow
it on untrusted input. Future authorized selectors must validate target
content type, tenant, store and existence before lookup/write. Database
composite foreign keys protect staging relationships, not generic targets.

Each field review is a revision record. Future locked review service appends
a new revision on edit or decision, never overwrites history, validates
typed values and required fields, and resolves all proposed fields before
approval. Rejected update fields retain existing values. Rejected creation
fields must be optional or have an authorized default. Commit records freeze
resolved row UUIDs and review revisions, request fingerprint and operation
ID. One successful applied commit per row; later changes require a new job.
Future atomic commit services lock jobs, rows and business targets; recheck
authorization, entitlements, approved revisions, stale target fingerprints,
uniqueness, and actual target model validation. No direct generic save.
No staged row changes a business record automatically. Model clean does
not run on ordinary save; direct database writes are not application APIs.

JSON shape checks and composite foreign keys protect staging records.
Counts and row/review/commit aggregate consistency are future service rules.
The model stores SHA-256 fingerprints but does not compute them. Private
storage, retention, safe CSV exports (formula injection protection), size
limits, quotas, real approval, locking and transactional idempotency are
future services. No file contents or credentials are seeded. Ten import
permissions and XLSX Boolean entitlement are seeded, with no pricing or
plan assignments. No new dependencies, FastAPI or React changes.
