# PLT-006 — Procurement and supplier payable model foundation

One purchases application, fifteen models. Purchase orders, physical receipts
and supplier invoices are separate records. No automatic inventory posting or
real payments. SupplierProduct binds a real supplier to a SKU and optional
packaging; code is unique per supplier. All financial quantities use Decimal
(20,6), exchange rates Decimal(20,10); tax rate Decimal(9,6). Tax-exclusive
totals are represented, not a jurisdictional tax engine.

Order lines snapshot SKU, name, package conversion and negotiated price.
Receipt and invoice quantities are base units; receipt costs are per base
unit in organization valuation currency. Expense allocations are in receipt
valuation currency; future service validates currency and allocates exactly
the expense total before posting. Exchange rate is organization currency per
document currency unit; future service validates rate=1 for matching currency,
rounding, conversion and tax recoverability. Later cost corrections need a
valuation mechanism, not editing historical movements. Service procurement
uses order/invoice lines without physical receipts.

Goods receipts permit partial delivery with separate accepted and rejected
quantities. The future posting service locks order/lines, checks cumulative
accepted quantity, validates tracking and eligibility, creates stock lots or
serials and records receipt movements using existing operation ID and source
UUID fields. Receipt cost and balance updates must be atomic. Rejects are not
posted as normal inventory; retained inspection stock needs explicit quarantine
workflow. Draft records do not change stock. Serial receipts and returns use
one unit per line. Return lines validate original lot/serial and individual
accepted quantity; cumulative limits and current availability need locks.

Invoices can match order lines and optional receipt lines. Supplier invoice
numbers are supplier scoped. Payment allocations and credit notes match supplier
and currency via composite foreign keys. No exchange settlement or bank
integration. Outstanding payable is derived from posted allocations and credit
notes, not a manually maintained amount. Future services prevent overpayment,
over-invoicing and duplicate posting with transactional validation. A credit
note is not a stock movement. Supplier payment reference is organization scoped;
external transaction references alone are not idempotency keys.

Composite FKs enforce organization, supplier, currency, store, order, receipt,
SKU and packaging consistency. Model clean checks are not automatic on save.
Posted document immutability, line/header totals, financial rounding, all
aggregate sums, source fingerprints, concurrent posting and role enforcement
are future services. No accounting ledger, GST compliance claim, invoice
upload, serializers, views, React or FastAPI application changes.

Eleven procurement permission codes are seeded; only organization owners and
admins receive cost and payment grants. Store managers have scoped procurement
operations, inventory clerks can read suppliers and receive goods. Future
serializers must omit sensitive cost fields from unauthorized users.

Supplier history, open-order expected delivery and posted-invoice due-date
queries have dedicated composite indexes. Outstanding balances still require
posted allocation and credit sums; there is no separate unpaid-status field.

Verify with make django-test-db-up and make django-check.
