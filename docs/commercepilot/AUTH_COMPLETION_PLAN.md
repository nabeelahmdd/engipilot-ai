# Identity completion plan

Owner is technical reviewer/auditor; developer implements, tests, pushes draft
PRs and corrects CI. Never merge or push directly to main without owner approval.
Use current GitHub PR/CI evidence, not stale status notes. Stacked PRs must be
retargeted in dependency order after approved merges.

## Current baseline

ENG-009 through ENG-013: draft PRs #13–#17; CI passed, 93 tests at ENG-013
(commit 5b11fec). These changes are not yet in main.

## Remaining work in dependency order

1. ENG-014 Google OAuth/OIDC: PKCE, one-time browser-bound state and nonce,
   exact redirect allowlist, server-side exchange and trusted JWKS retrieval,
   signature/issuer/audience/expiry/nonce validation, social identity uniqueness,
   explicit secure account linking (never auto-link by email), shared sessions,
   provider configuration, migration, API and security tests. Stage 1 contains
   only proof/claim primitives; Google feature must stay disabled until complete.
2. ENG-015 Apple: provider-specific OIDC, signed client secret, secure callback,
   state/nonce and account-linking policy; key rotation and mocked provider tests.
3. ENG-016 GitHub: OAuth authorization-code flow with PKCE/state, stable provider
   user ID, verified email handling without automatic account linking, tests.
4. Secure signup and enrollment for OTP/mobile and supported social flows;
   account ownership proof, linking/unlinking, duplicate and race handling,
   initial password setup and mobile recovery, session revocation and versioning.
5. Authorization and abuse hardening: server-side RBAC, least privilege,
   staff stronger-auth policy, account-aware credential throttling, shared
   ingress configuration, privacy-safe security audit events.
6. Reliability: bounded OTP/state/rate bucket retention and cleanup, email/SMS
   worker retries and leases, replay, concurrent login/refresh/logout/rotation
   and account-linking tests; operational worker and migration configuration.
7. Final validation: full CI (Ruff, mypy, PostgreSQL, Alembic, pytest, React,
   Docker), end-to-end offline provider test suite, configuration matrix,
   threat review, API examples and deployment/rollback instructions.

## Release gates

Every milestone has a draft PR, tested exact head commit and explicit evidence.
Do not skip failing tests or claim production-ready solely on CI.
Real provider credentials, OAuth callback registration and live SMTP/SMS
delivery must be validated in an authorized environment. Never invent secrets,
make live paid calls or expose credentials; report these as owner-dependent
blockers until evidence exists. Human approval and merge are separate.
Catalog/cart/orders and agentic AI remain later product phases; this plan
covers the current identity/authentication phase.

## ENG-014 stage 2

Add provider-bound persisted OAuth proof and unique social identity storage.
State is consumed atomically before external exchange; a failed exchange needs
new authorization. Verifiers are encrypted and erased on consumption. The
feature stays disabled until full HTTP/session/linking integration passes CI.

## ENG-014 stage 3

Google login only for previously explicitly linked accounts. Link initiation
requires current password plus a valid local bearer session; completion is
bound to that exact account, session and auth version and requires provider
proof. No email matching auto-link or implicit signup. Frontend callback
receives code/state, posts them to the matching API and clears the URL; it
must retain or refresh the local bearer for linking. Google is opt-in.

## ENG-014 evidence

Exact head 8e00ae643c13324263472accaa9699fc6ad40c3c: CI run 46416557533 (113 passed, 6 warnings),
Python, PostgreSQL, migrations, schema, web and both Docker builds green.
Provider exchange mocked; live Google credentials and registered callback
remain unvalidated. Draft PR #18 remains unmerged.

## ENG-015 stage 1

Apple signed client secret and provider-specific identity verification.
Apple web authorization requires HTTPS registered domain and form_post when
requesting email. Do not assume Google PKCE parameters are supported by Apple.
Keep feature disabled until browser callback, explicit linking and tests land.
References: https://developer.apple.com/documentation/signinwithapplerestapi
and https://developer.apple.com/documentation/signinwithapplerestapi/request-an-authorization-to-the-sign-in-with-apple-server.

## Identity QA gate (2026-11-30)

Maintain [IDENTITY_TEST_MATRIX.md](IDENTITY_TEST_MATRIX.md) for every provider
and endpoint. Run complete tests with identity statement/branch coverage and
JUnit evidence in CI. Add independent-connection PostgreSQL concurrency tests
rather than treating savepoint scenarios as concurrent proof. Keep case status
accurate: automated, pending implementation, or live-provider validation.
Review uncovered branches; do not reduce assertions or exclude security paths
merely to improve the coverage percentage.

Exact head 415c15c5de33c715d9ed38098bb3c18c9a92fbb6: CI run 46442223785 passed, 158 tests, 6 warnings, 81% combined identity coverage. Apple fixed-origin token exchange and JWKS transport added with offline tests; callback, configuration and linking remain pending. Apple stays disabled.

## Owner priority revision — 2026-12-01

Defer unfinished Apple/GitHub and live social-provider setup. Preserve existing
code and tests. Prioritize ENG-017 OTP registration, ENG-018 RBAC, ENG-019
independent package installation, then relevant hardening and final QA.

ENG-017 stage 1: separate signup-purpose challenge table and service, no user
created until proof succeeds, bounded identifier sends and guesses, encrypted
delivery payloads, PostgreSQL transaction advisory lock per normalized
identifier, uniqueness conflict fails closed without modifying an account.
Provider and public-registration flags both required. Do not expose routes
until delivery worker and end-to-end tests are implemented. Add migration
and preserve database schema checks.

ENG-018: generic roles, permissions and role assignments; least privilege,
server-side permission checks, audited trusted assignment/revocation, no
self-promotion, live permission state and privilege tests.

ENG-019: build a versioned independent wheel with owned migrations and
injectable configuration/database adapters; isolate domain models from host
apps, document worker lifecycle and install into two isolated FastAPI
applications (password and OTP). Verify package installs, migrations and API
flows in CI. Never share signing keys or database credentials across unrelated
deployments. No PyPI publication without separate approval.

ENG-017 stage 2: expose signup request/verify only when public registration and
corresponding OTP method are enabled. Run `make signup-otp-worker` separately
from login OTP workers. Registration request accepts only the identifier;
verification creates a passwordless account and a browser session atomically.
No implicit signup through existing login endpoints. Live providers remain
configuration-dependent; tests inject delivery adapters.

## Standalone repository release decision

Owner requested a separate repository for the reusable Identity product. Proposed
private repository `nabeelahmdd/fastapi-identity`, distribution name
`fastapi-identity` (private distribution initially), import `fastapi_identity`.
No public publication or package-name reservation implied. Complete and test
OTP signup and RBAC in the current stack; extract only identity source, owned
migrations, worker entrypoints, tests, examples and necessary CI configuration
into the separate repository. Do not transfer commerce domain code, environment
files, credentials, customer data, or unrelated application history. Preserve
existing CommercePilot code until the standalone package passes tests and a
separate integration PR replaces it with a pinned private package dependency.
Each application gets isolated DB, issuer/audience, encryption and signing keys.
The separate repository must exist and be accessible to the GitHub connection
before transfer; repository creation is not exposed by the current connector.

## ENG-018 foundation

OTP signup head db7dff8d5b330fb4ff329ca162680a92a3b6679e passed CI
46656022196: 170 tests, 6 warnings, 81% combined identity coverage.
RBAC foundation adds normalized role/permission/assignment models and a live
server-side authorization dependency. No role or permission is implicitly
assigned, even for is_staff users. Trusted provisioning, mutation auditing,
permission revocation and full API/concurrency tests remain required.

The new target repository nabeelahmdd/fastapi-identity exists, has write access,
but is empty and public as verified by the connector. Do not transfer source
until the owner makes it private (or explicitly authorizes public publication).
Initialize its default branch before opening extraction PR. No secrets or data.

## ENG-018 stage 2 — trusted provisioning

Foundation head faaef1c2303f1520f47eebeaa25ee6f67d52dec1 passed CI
46658692639 (175 tests, six warnings, 80% combined identity coverage).
Add a trusted application/operator-only provisioning service, atomic audit rows,
and a transaction advisory lock for management writes. No public mutation API.
An operator label is an attribution supplied by trusted infrastructure, not
an authentication mechanism. Host applications must authorize their operators;
never invoke provisioning from an untrusted HTTP handler. Role and permission
names are application-defined; account creation grants no privileges.
Owner authorized the target fastapi-identity repository to be public. Neutral
README exists; extract reviewed source only after license, secrets and data
review. No PyPI publication without approval. Existing PRs remain unmerged.
