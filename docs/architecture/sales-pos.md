# PLT-007 — Sales, returns and barcode POS model foundation

Twelve models in one sales application. Customers, registers, sessions, cash
movements, sales, lines, stock allocations, payments, returns, return lines,
return stock allocations and refunds. No checkout API or inventory posting.
The existing catalog identifier, packaging and store assortment models are
reused; no duplicate barcode schema. Sale is the invoice record, with a
unique invoice number at completion. Sale/return exchange_reference is an
optional correlation UUID; exchanges are a return plus replacement sale.

All quantities and money are Decimal(20,6), tax rate Decimal(9,6). Pricing
snapshots are per selling unit/package; return quantities are base units and
return unit price snapshot is per base unit. Tax-exclusive header totals
include signed rounding adjustment. Actual currency-specific rounding,
tax breakdowns, package pricing, discounts, invoice numbering, line totals
and cost computations belong to future services. Sale currency is validated
against organization currency on model clean; other records match the sale
or session currency via composite FKs. Currency changes after posting must
be governed by a service. No legal tax-compliance claim.

A register has at most one open session. Session stores currency and closing
cash values; expected cash may be negative if discrepancies exist, actual
cash cannot. Cash movements represent non-sale cash events; net cash
payments and refunds are counted separately. Later payments and refunds
can use a different session in the same store. Cash tender/change relation
is constrained; noncash has no tender or change. Credit is not a payment
method: unpaid balances are derived from posted sales/returns/payments/refunds.
Credit requires a customer and authorization; customer exposure and limits
are future locked checks. No wallet or cross-invoice allocations.

Sale stock allocations represent actual base-unit deductions; quantity, lot
or serial tracking is validated via existing inventory validators. Serial
allocation quantity is one, no duplicate serial within a sale. A service SKU
has no allocation. Return lines reference original sale lines; return stock
allocations reference original allocations, model clean checks exact lot,
serial, cost and quantity and destination disposition. Initial returns and
refunds are same-store only. Composite FKs protect tenant, store, SKU, parent
document, currency and original-payment consistency. Nullable relationships
use PostgreSQL MATCH SIMPLE; tracking shape and exact original lot/serial
identity must also be checked by transactional services. Model clean is not
automatically called by save.

Future checkout must lock affected balances, serials and sale records,
validate FEFO/sellability, enforce idempotency and stock sufficiency, write
immutable SALE/SALE_RETURN movements and update balances atomically.
Return, stock allocation and refund cumulative limits, posted state checks,
cash reconciliation, credit limits, completed document immutability, external
payment reconciliation and final monetary calculations are deferred. No
external bank/card/UPI execution; no sensitive payment card data stored.

Sixteen sales permission codes are seeded. Separate customer.create lets
cashiers create basic customers without broad customer.manage or credit
rights. Runtime API must scope own session, store, customer fields, payment
recording and authorization, and hide costs. No existing FastAPI or React
behavior changes. No serializers, scanner UI, PDFs, offline sync or APIs.

Verify with make django-test-db-up and make django-check.
