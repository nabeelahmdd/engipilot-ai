# Decisions — CommercePilot AI

| ID | Decision | Explanation |
|---|---|---|
| CP-001 | Retain existing core/identity architecture | We already have usable authentication, DB, tests, Docker, CI, frontend setup |
| CP-002 | Retire org/project business modules | These are engineering tenant/project concepts, not required for the single-store commerce capstone |
| CP-003 | Preserve historical migrations | Never rewrite Alembic revisions; guard table removal if prior data exists |
| CP-004 | Display CommercePilot AI everywhere user-facing | README, API metadata, health response, React page, HTML |
| CP-005 | Keep `engipilot_ai` import package and `engipilot-ai` repo temporarily | Prevent unnecessary lockfile/import/CI/Docker/migration churn |
| CP-006 | Backend first, AI after | Tools call real authorized services instead of bypassing domain logic |
| CP-007 | No real payments or refunds | Only simulated checkout and returns |
| CP-008 | Developer-led, phase-wise UV development | Assistant implements/tests/pushes; owner reviews, audits and approves merges |
| CP-009 | Preserve React shell for later | Not on early critical path but reusable |
| CP-010 | Model output cannot override domain authorization | Shared service boundary for REST, MCP, agents |

## Deferred
- End-to-end technical rename (package, GitHub URL, DB, Docker image names)
- Provider selection, vector DB, trace platform, production hosting
- Redis/queue background processing beyond measurable need

## Identity reuse boundary

- **Reusable auth core:** `users`, hashed passwords, verification, sessions,
  refresh/CSRF, credential recovery, shared settings, email delivery and tests.
- **Account identity:** `users` stores a verified login identifier, names,
  flags and a generic `is_staff` value (default false). No staff registration
  or self-promotion endpoint exists. Database state, not JWT role claims, must
  decide staff authorization for every protected administrative operation.
- **E-commerce extensions:** customer addresses, saved payment methods (never
  raw card data), carts, orders, loyalty, seller/shop profiles and preferences
  live outside `modules/identity/`, joined by `user_id` or `user_uuid`.
- **Portability:** reuse Identity as a documented starter module for FastAPI,
  but copy/rebase migrations only in a fresh project, configure secrets per
  deployment, rename branded email text and configure the project-specific
  authorization policy. Existing deployed Alembic migrations remain immutable.
- **Current scope:** public registration/login works by email. The mobile
  column and its verification flag anticipate optional phone-first login;
  no OTP/SMS mobile authentication has been implemented.

## Authentication methods — ENG-008

- **Email OTP codes**, not email magic links, are the chosen optional email
  passwordless method, allowing a code received on one device to be entered
  on another. An OTP verification or login flow is **not yet implemented**.
- Declare supported authentication methods in one nested `auth` config object:
  email/password, email OTP, mobile/password, mobile OTP, Google, Apple, GitHub.
  Require at least one method to be configured.
- Each provider remains optional; share account, session, JWT, refresh and
  logout services. Provider secrets and policies are separate configuration.
- **Database migrations are independent of authentication feature flags.**
  ORM models remain registered even when a method is disabled.
- Feature flags are **not security controls until routes and services
  enforce them**. The first ENG-008 commit defines and validates settings
  only; existing email/password behavior remains unchanged.
- Make each implementation topic a separate branch/commit reviewed with
  GitHub CI before the next topic.

## Authentication enforcement — ENG-009

- Fail startup on any enabled unimplemented method; no silent downgrade.
- Compose method and registration routers at startup. Signup can be disabled
  without blocking existing account verification or recovery.
- Enforce the policy in service entry points before side effects. Disabled
  operations map to HTTP 404 at the application boundary.
- Keep sessions, logout and profile independent of login providers. Disabling
  a login method does not revoke sessions; revocation is separate.
- Feature configuration is immutable and deployment-scoped, not a live toggle.

## Shared session issuance — ENG-010

- Provider validates proof and locks the current account in the same DB
  transaction that creates session and initial refresh credential. The shared
  service cannot replace authentication; no public arbitrary-user issue API.
- Shared issuance does not commit. Any failure rolls back caller changes,
  including future OTP consumption, session and refresh credential insertion.
- Preserve verified-email policy for all current authentication operations.
  Phone-first support requires coordinated issuance/access/refresh changes.
- Browser CSRF and refresh cookie contracts remain unchanged. Native issuance
  is internal only. Do not log or serialize internal credential results.

## Email OTP — ENG-011

- Existing active, verified accounts only. Unknown/unverified/disabled users
  receive the same accepted request shape with a dummy challenge ID.
- Separate keyed HMAC (not plain hash of six digits) binds code to challenge,
  email and account authentication version. Use constant-time comparison.
- Serialize via user lock; bounded guesses and issuance; commit failed guesses
  before returning generic 401. Roll back successful consumption on issuance error.
- Expired jobs are not sent by the worker; already claimed mail may be delivered
  late, but superseded/expired codes cannot authenticate. SMTP is at least once.
- OTP-only deployments need separately provisioned verified accounts. Do not
  equate passwordless login with signup or email-ownership recovery.

## Mobile OTP — ENG-012

- Require canonical E.164 identifiers; no implicit region or legacy number rewrite.
- Existing verified mobile accounts only; enrollment and signup are separate.
- Preserve email OTP MAC format; use shared policy with channel-separated keys.
- Shared session issuance validates the actual proof channel. Existing sessions
  require at least one verified identity; identity changes must revoke sessions
  and increment auth_version. Email/password and email recovery remain email-only.
- SMS challenge doubles as the durable delivery record; use expiring leases,
  bounded retry, encrypted payload, terminal payload clearing and no code logs.
- SMS is vulnerable to SIM swaps and is not phishing-resistant MFA. Do not use
  this flow as a substitute for stronger staff authentication.

## Mobile/password — ENG-013

- One account password hash for both identifiers; prove the selected verified
  identifier independently. Feature gates apply to HTTP and service callers.
- Read proof snapshot, verify Argon2id outside row locks, then recheck account
  ID/version/hash under lock before issuing a channel-verified session.
- Expose shared authenticated password change if either password login is
  enabled, but require an eligible verified identifier and the old password.
- No public mobile signup or recovery in this change. Existing pre-provisioned
  verified users with passwords can sign in without SMS provider credentials.
