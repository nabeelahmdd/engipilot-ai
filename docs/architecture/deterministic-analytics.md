# PLT-008B — Deterministic analytics foundation

Five models: DailyStoreMetric, DailySkuMetric, DailySupplierMetric,
AnalyticsRuleConfig and InsightSnapshot. These are reporting projections,
not financial accounting or authoritative inventory balances. No automatic
aggregation, scheduler, AI calls or business writes.

Daily snapshots have store-local business date, frozen IANA timezone,
UTC period boundaries, source cutoff, computed time, calculation version and
currency. Future aggregation resolves actual local midnight boundaries
including DST, uses repeatable source snapshots and rebuilds affected days
after corrections. One current projection per scope/day; no zero-filled
historical inventory guesses. SKU stock values are nullable together when
historical closing inventory is unavailable. Quantities are in SKU base units;
never sum heterogeneous quantities across SKUs. Expiring excludes expired;
sellable excludes reserved, non-sellable locations and ineligible lots.
Inventory value uses organization valuation currency and actual cost policy.

Completed sale and posted return dates determine revenue recognition.
Gross sales excludes tax; discount and net return revenue are positive
components; net revenue = gross sales - discounts - return net revenue.
Gross profit = net revenue - COGS + recovered cost. Returns can exceed
same-day sales; recovered cost excludes unrecoverable loss. Payments/refunds
are recorded on their own posting dates and not treated as revenue.
Amounts use Decimal(24,6); actual currency rounding and source
reconciliation remain future services. Supplier metrics use organization
currency with frozen FX; on-time/late counts describe distinct due-order
cohorts, not receipt counts. Due orders not fully accepted by promised
deadline count as late; future aggregation computes this once per order.

Versioned organization rules and optional store overrides configure
lookback, minimum selling days for fast movement, slow/dead age thresholds,
expiry warning and replenishment lookback. No rule seeded; future service
freezes rule versions once used. Classification considers stock availability,
days since last sale or first receipt for never-sold products, and sufficient
history. No sales history is not automatically dead stock. Replenishment
suggestions combine demand, lead time, safety stock, available inventory,
open purchase orders, minimum order quantity and multiples. Insights are
evidence-backed snapshots with SHA-256 deduplication, not automatic purchase
orders; future services calculate and enforce these rules.

Composite PostgreSQL foreign keys enforce tenant consistency for stores,
SKUs, suppliers, units, lots and rule configuration. Optional rule store
override is validated on model clean and must be checked in services.
JSON evidence/recommendation object checks and snapshot shape constraints
protect reporting data. Model clean is not automatically called on save.
Six permissions are seeded; store roles receive no cost_read. Runtime access,
cost redaction and analytics.basic/advanced entitlements remain service work.
Existing FastAPI/React code and dependencies are unchanged.
