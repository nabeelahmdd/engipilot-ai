# PLT-005 — Universal inventory model foundation

One inventory application and twelve concrete models. Existing catalog,
organization, user, billing, FastAPI and React application models are unchanged.
Inventory is a store/location/SKU/optional-lot balance; a null lot is treated
as equal for bucket uniqueness. All amounts and quantities use Decimal(20,6).
Availability is unreserved physical quantity, not sale eligibility. No
reservation service exists; keep reserved zero until it is implemented.

Quantity and lot modes support configured SKU precision; serial mode uses
whole units and per-item acquisition cost. Service SKUs (none) are rejected by
model validation. A lot belongs to a SKU across stores; expired stock remains
physical stock. FEFO, expiry in the store timezone, quarantine, recall and
location sellability checks are future transaction/service rules. Serial
numbers are unique per organization and SKU; optional single IMEI is unique
per organization and is 15 digits (not carrier verification). Dual IMEI and
combined lot/serial tracking are deferred. Typed mass measurement supports
unique-item weight. Metadata is not the source of financial values.

Stock movements are append-only: PostgreSQL rejects row UPDATE/DELETE even
via direct SQL. This does not protect against a privileged database owner
dropping/disabling the trigger or TRUNCATE; production roles must deny DDL
and TRUNCATE. Ledger rows snapshot quantity, unit, cost, currency, source
and actor. Operation/line uniqueness is not full idempotency; the future
posting service must compare request fingerprints and replay original results.
Composite FKs enforce tenant, store/location, and SKU/lot/serial consistency.
Model validation of tracking/precision/status is not automatically run by
ORM save; direct writes are not a supported inventory posting interface.

Future service: atomic transaction, deterministic lock order, safe creation
of missing balance buckets, eligibility checks after locks, movement insert,
balance and serial update, and cost snapshot in the same transaction. No
posting services are implemented. Never edit posted ledger rows to correct
stock; post compensating movements. Weighted-average cost is per bucket;
serialized item acquisition cost is individual. Define exact rounding and
value reconciliation in posting services. No financial accounting claims.

Adjustments are draft/posted/cancelled; draft does not change stock. Counts
record a quantity/time snapshot and optional movement watermark; watermark
alone is not a concurrency fence because sequences are not commit ordered.
Reconciliation must lock affected buckets and detect intervening movements
or re-count. Approved differences create an adjustment. Transfers use
source-owned non-sellable transit location; full dispatch/receipt only.
Dispatch stores cost per line, and future posting must preserve value and
isolate per-transfer quantities (e.g. dedicated transit bucket/location).
No partial dispatch, loss settlement or automatic transfer posting here.

Role seed adds nine inventory permissions. Store managers cannot read cost;
clerks can read/receive/count, cashiers/viewers read only. Runtime store
scope, both-end transfer permission, entitlement and role checks are future
services. Reorder policy stores thresholds, lead time and order multiples;
forecasting and reorder computation remain deferred. Location hierarchies
are checked in clean (depth 32), concurrent reparenting must use a lock.

Verify with make django-test-db-up and make django-check. No serializers,
views, APIs, AI, purchasing, sales, or migration of former-client records.
