# PLT-003 — SaaS subscription and entitlement schema

Django is the system of record. The billing app introduces nine models:
Plan, PlanVersion, PlanPrice, Feature, PlanEntitlement, Subscription,
BillingCustomer, BillingEvent and UsageCounter. Organization is the
subscription boundary. No changes to accounts, FastAPI or React behavior.

## Plan configuration

Plan code and version are stable; versions start at one. Draft versions have
no publication timestamp; published and retired versions have one. Each version
has one price per currency and monthly/yearly interval; decimal amounts are
nonnegative, including free pricing. Currency is ISO-shaped, not an exhaustive
currency registry. No plans or prices are seeded: commercial decisions remain
unapproved. Price and entitlement immutability after publication, currency
minor-unit rounding and version transitions must be implemented in transactional
services before payment operations. Price references preserve subscription
history; services must not mutate a subscribed plan or price.

Feature codes identify boolean, resource limit or metered quota features.
Thirteen codes are seeded but none are automatically enabled. Missing or
disabled entitlements deny subscribed features. Disabled entries carry no
limit/reset. Enabled boolean features have no quota/reset; resource quotas
are lifetime/current-resource counts with no reset; metered quotas reset
each billing period. Null enabled quota means unlimited, zero means zero.
Cross-table feature-type consistency is checked by full_clean; future
services must call it, including for imports and administrative writes.

## Subscription lifecycle

Current statuses are trialing, active and past_due; a partial unique index
allows only one such subscription per organization. Cancel-at-period-end
is a flag on a current subscription, not a new subscription status.
Cancelled and expired are terminal with ended_at; cancelled also has
cancelled_at. Current periods have positive duration and start no earlier
than started_at. Trialing requires a trial end. This schema does not decide
whether a past-due subscription has grace access or automatically expire
subscriptions. Future service must evaluate actual UTC dates and state under
a lock, preserve history and restrict feature access without deleting data.
New subscription creation must verify publication, active pricing and
permitted currency; the model clean rejects draft prices for current
subscriptions. Retired versions remain usable for existing subscriptions.

Provider codes are opaque namespaces; internal subscriptions have no external
ID and external subscriptions require one, unique per provider. Customers have
one external identity per organization/provider and cannot be shared across
organizations. Events deduplicate provider/event ID; organization may be
unknown until trusted reconciliation. Do not store raw payment payloads,
card details or credentials. Future webhooks must verify signatures before
processing, isolate provider account/environment namespaces, handle retries
and out-of-order events, and enforce exactly-once business effects.

## Usage and security

UsageCounter is unique per subscription, feature and period start, with a
nonnegative count and valid interval. PostgreSQL composite FK enforces the
subscription organization even on direct writes. Model clean requires a
metered feature. Future services derive canonical billing periods, validate
the applicable entitlement, account for retries and lock quota increments.
Resource limits count active source records atomically; do not use metered
counters for stores or staff. No runtime quota enforcement yet.

OWNER gets billing.read and billing.manage; ORG_ADMIN gets billing.read.
Other roles receive neither. Subscription access never overrides role or
object authorization. Security, data isolation and revocation are not paid
features. Data exports and renewal access after expiry must be defined in
the later entitlement policy.

The data migration is idempotent; reverse is no-op to preserve referenced
registry records. No gateway integration, API, serializers, live charge,
frontend change or AI feature is included.
