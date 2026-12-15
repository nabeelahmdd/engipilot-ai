# CommercePilot AI — Live status

## PLT-009B2 — Email identity (in review)

Single-use email registration and recovery proof, disabled by default. See `docs/architecture/email-identity.md`.

## PLT-009B1 — Verified web session and onboarding (merged, PR #39)

Limited session endpoints, shared attempt counters and atomic owner onboarding. Public signup and mobile auth deferred. See `docs/architecture/web-session-onboarding.md`.

## PLT-009A — Shared access and entitlement services (merged, PR #38)

Default-deny scope checks and read-only entitlement decisions. See `docs/architecture/access-entitlements.md`.

## PLT-008B — Deterministic analytics (merged, PR #37)

Five reporting models and rule/insight schema. See `docs/architecture/deterministic-analytics.md`. Aggregation services deferred.

## PLT-008A — Generic imports (merged, PR #36)

Seven models and nine registered import targets. Review revisions and selective commit staging; services deferred. See `docs/architecture/generic-import-engine.md`.

## PLT-007 — Sales and POS schema (merged, PR #35)

Twelve sales models, stock allocation, payments, returns and tenant constraints.
Checkout services deferred. See `docs/architecture/sales-pos.md`.

## PLT-006 — Suppliers and purchases (merged, PR #34)

Fifteen procurement models, tenant constraints and supplier payable schema.
See `docs/architecture/suppliers-purchases.md`. Posting services deferred.


## PLT-005 — Inventory schema (merged, PR #33)

Twelve inventory models, tenant and parent foreign keys, immutable stock
movement ledger, location/lot/serial tracking, adjustment/transfer/count and
reorder policy schema. Posting, reconciliation, FEFO, RBAC enforcement and
stock deduction are future services. See `docs/architecture/inventory-engine.md`.


## PLT-004 — Universal catalog schema (merged, PR #32)

One catalog app, fourteen models, tenant-safe relationships, typed attributes,
barcode identifiers, decimal packaging and store assortment. No inventory
balances, product APIs or sale logic. See `docs/architecture/universal-catalog.md`.


## PLT-003 — Billing schema (merged, PR #31)

One billing app, nine models, versioned plan pricing, organization-scoped
subscriptions and usage, provider reference/event deduplication, feature
registry and billing role grants. No commercial plans or prices are seeded.
No payment collection, entitlement enforcement or API endpoints yet.
See `docs/architecture/billing-entitlements.md` for design and review.

## PLT-002 — Organizations and RBAC schema (merged, PR #30)

Adds one organizations app with eight models and explicit PostgreSQL tenant
constraints. Seven predefined roles and eleven current permission codes are
seeded. Invitations store a digest and exactly one recipient. No public API,
permission enforcement, invitation delivery or billing integration is added.
CI passed: 42 Django, 187 FastAPI and 10 React tests. See
`docs/architecture/organizations-rbac.md`.

## PLT-001 — Django foundation (merged, PR #29)

Django is introduced under `apps/backend` using `config/settings.py` and only
`modules/core` and `modules/accounts`. Separate database services, a custom
User and test coverage are included. FastAPI and React remain unchanged;
Django API integration, organization memberships, RBAC, inventory, and AI
are future approved steps. CI passed: 14 Django tests in PR #29.

## 2026-12-15 PR #28 test isolation

Backend tests now select a dedicated `engipilot_test` database and establish
feature flags and a test-only Fernet key before FastAPI imports. Test-mode
settings ignore the development dotenv file. Email outbox startup validation
remains mandatory for email/password and email OTP deployments. The rate-limit
test scopes counter updates to its own records. CI and the check script run
Vitest in addition to frontend lint and build. PR #28 was merged after CI passed.

For local tests, run `make test-db-up`, then `make test`. The test database
uses port 5435 and does not share the development database volume.

## 2026-12-15 frontend work in progress

On `refactor/ENG-020-frontend-foundation` at `bcc5ae5`, local uncommitted web
changes add account routing, capability validation, form schemas, typed API
services, an in-memory session, route guards, theme preference, and 10 frontend
tests. Lint, typecheck, test, build, and diff checks pass with Node 22. No live
browser or API integration was verified in this pass. Reload requires fresh
sign-in because CSRF proof has no backend bootstrap route; cross-tab refresh
coordination is not supported. Inventory backend and UI are not implemented.
See `plan/current.md` and `apps/web/README.md` for evidence and limitations.

**As of:** 2026-11-30
**Current phase:** ENG-013 — Mobile/password authentication
**Previous PRs:** [PR #10](https://github.com/nabeelahmdd/engipilot-ai/pull/10) and [PR #12](https://github.com/nabeelahmdd/engipilot-ai/pull/12) merged
**Feature branch:** `feat/ENG-013-mobile-password-auth`
**Base:** ENG-012 draft PR #16 (stacked until owner approval)
**Previous migration:** PR #9 merged on 2026-11-24
**Product:** CommercePilot AI (internal `engipilot_ai` names intentionally retained)

## Delivered identity APIs

Eleven HTTP endpoints are implemented under `/api/v1/auth`:

- `POST /register`
- `POST /resend-verification`
- `POST /verify-email`
- `POST /login`
- `POST /refresh`
- `POST /logout`
- `POST /forgot-password`
- `POST /reset-password`
- `GET /me`
- `PATCH /me`
- `POST /change-password`

The APIs use JWT access tokens, server-side device sessions, single-use hashed
refresh credentials, CSRF proof for browser refresh/logout, Argon2id password
hashing, and encrypted token payloads in the email outbox.

## Acceptance and CI evidence

- **User local manual verification:** reported all 11 API flows working.
- **Python CI at `47cc4045` (2026-11-27):** Ruff lint and format, mypy,
  PostgreSQL smoke, Alembic upgrade and schema alignment, and pytest passed.
- **Automated test suite:** 58 passed, 6 warnings.
- **Web CI at `47cc4045`:** lint, typecheck and build passed.
- **Docker image builds at that check:** queued; recheck latest PR head.
- **ENG-007/008:** merged; ENG-009 CI passed (79 tests, 6 warnings), approval pending.

## ENG-007 hardening progress

### Implemented — public auth request throttling

Commit `33c1ea4` and follow-up formatting/model-test fixes introduce a
PostgreSQL-backed fixed-window rate limiter for six public endpoints:
register, login, resend verification, verify email, forgot password, and reset
password.

- Default: **12 requests / 60 seconds per source IP per endpoint**.
- Configure with `AUTH_RATE_LIMIT_MAX_REQUESTS` and
  `AUTH_RATE_LIMIT_WINDOW_SECONDS`.
- Counters use a hash of the endpoint and client IP, never a raw IP column.
- Limit response: HTTP `429` with a `Retry-After` header.
- Atomic PostgreSQL upserts make counters shared across API processes.
- Adds the Alembic revision `c79e25a7fd46` and an HTTP regression test.

**Local upgrade requirement:** After pulling the feature branch, run
`uv run --locked alembic upgrade head` against the intended development DB
*before* calling the updated endpoints.

### Remaining before production deployment

1. Test concurrent refresh, logout, and password-change/reset operations.
2. Add rate limiting and bot/DDoS protection at the trusted ingress, and
   confirm the reverse-proxy/IP trust configuration. IP throttling alone does
   not stop distributed credential attacks.
3. Schedule cleanup of old `identity_rate_buckets` records; e.g. a daily
   database task can delete rows older than 24 hours. Do **not** run that
   against an unintended database.
4. Validate email outbox retry/lease handling, and configure a persistent
   worker and a non-local SMTP adapter for production.
5. Recheck the latest CI/Docker jobs and inspect the complete PR diff.
6. Review the current ENG-009 PR and its CI before merging.

## Upcoming product phases

- **B2 — Catalog:** categories, product variants/SKUs, price and inventory
  models; search/filter/pagination and authorization.
- **B3 — Cart:** authenticated customer cart, quantities, prices and isolation.
- **B4 — Simulated orders:** atomic checkout, stock changes, idempotency.
- **B5 — Domain hardening:** audit, authorization and concurrency checks.
- **A1–A6 — Agentic AI:** LangChain, LangGraph, MCP, RAG, multi-agent, memory,
  evaluations, observability and model routing.

Start B2 from updated `main` after the current identity work is accepted.

### Email delivery (2026-11-29)

The feature branch includes a PostgreSQL-backed transactional email outbox,
Fernet-encrypted token payloads, SMTP settings (local Mailpit and TLS-protected
remote providers), a continuous polling worker, bounded retries, and lease
recovery. Use `make email-worker` alongside the API; see README for setup.
At-least-once delivery may produce duplicates after crashes.

### E-commerce Identity compatibility (2026-11-30)

The User model remains a reusable authentication identity, not a commerce
customer profile. An additive migration introduces `users.is_staff`
(default false) and `ck_users_has_identifier` (at least one nonblank
email/mobile identifier). Public registration rejects unknown fields, including
staff assignment; own-profile writes cannot elevate privilege. Staff access to
future catalog-management APIs must be enforced server-side against the
authenticated, active user, not just by checking a frontend flag.

**Upgrade note:** PostgreSQL rejects the check-constraint migration if any
existing `users` rows lack both email and mobile. Inspect and repair those
records deliberately; do not delete them or stamp Alembic ahead.

### ENG-008 — Config-driven authentication (stage 1)

Merged as PR #12 after ENG-007.
Adds nested authentication-method settings and configuration tests only.
Defaults retain email/password functionality. Email OTP (numeric/code-based,
cross-device), mobile OTP, mobile/password and social authentication remain
**unimplemented**. ENG-008 flags were descriptive; ENG-009 adds enforcement. Alembic model
discovery remains unconditional.

### ENG-009 — runtime enforcement

- Fail startup for enabled unfinished providers; email/password is the only
  implemented method. Disabling signup alone is supported.
- Router composition removes disabled routes from routing and OpenAPI.
- Service guards run before DB, hashing, token and email operations.
- Signup policy is separate from verification, recovery and existing login.
- Shared refresh, logout and profile remain independent of provider flags.
- Flags are startup policy, not session revocation; restart all workers when
  changing environment. No schema or dependency changes.
- CI passed on `d5667ab`; review/merge pending.

### ENG-010 — shared session issuance

- Extract initial session, refresh credential, CSRF and JWT issuance from
  email/password proof. Preserve API and existing Python service contracts.
- Providers authenticate, lock/re-read current user and own the transaction;
  shared issuance requires the transaction and rechecks active/verified email.
- One-time proof consumption and issuance can be atomic in the next OTP PR.
- Existing refresh/logout/access policy and browser cookie contract unchanged.
- Native issuance is internal only; native refresh/login APIs are not added.
- No migrations or dependencies; pending CI and owner review.

### ENG-011 — email OTP login

- Opt-in existing verified email accounts only; no automatic signup or account
  activation. OTP-only deployments must provision verified accounts separately.
- Six digits, 5 minute TTL, 5 guesses per challenge, 60 second resend cooldown,
  3 challenges per account per rolling hour, plus existing IP rate limits.
- Opaque challenge ID, separate HMAC key, encrypted expiring outbox payload.
- User row lock serializes request/verification; failed attempts commit, success
  consumes proof and issues credentials in one transaction. Account auth version
  invalidates outstanding challenges after password/security changes.
- Additive migration; retention cleanup and production ingress limits remain
  operational requirements. No native HTTP flow or OTP registration yet.

### ENG-012 — mobile OTP

- Existing active verified E.164 mobile accounts only; no implicit registration.
- Shared OTP policy and channel-separated HMAC; independent SMS encryption key.
- Durable SMS dispatch with leases, expiry, bounded retries and Twilio adapter.
- Session issuance checks the actual proof channel; access, refresh and profile
  accept either verified identity. Email/password still requires verified email.
- Run the dedicated worker with `python -m engipilot_ai.modules.identity.services.sms_worker`.
- No live SMS delivery tested; configure Twilio sender/region compliance first.

### ENG-013 — mobile/password

- Optional login for existing verified E.164 mobile accounts with an existing
  password hash; no automatic registration, enrollment or password setting.
- Share password proof and session issuance with email login, recheck user ID,
  password hash and auth version under the account lock before issuance.
- Authenticated password change works with either enabled password identity;
  changes revoke all sessions and invalidate older OTP challenges.
- Email password recovery stays email-only. Mobile-only recovery and secure
  initial password provisioning remain separate flows. No migrations/dependencies.
