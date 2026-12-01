# Identity app — test-case matrix

Scope: identity domain, API contracts, persistence, security, worker behavior
and deployment configuration. No live production data or provider calls in CI.

Status: **A** = automated scenario exists (pass/fail must be checked on exact
CI head); **N** = new test in this change, CI validation required; **P** =
pending additional test or feature; **L** = live/staging test requires provider
configuration. P0 = release-blocking security/correctness; P1 = important
functional/reliability; P2 = operational/UX. A row can group several assertions.
No test is declared passed solely because it exists.

| ID | Priority | Scenario / steps | Expected outcome | Status / evidence |
|---|---|---|---|---|
| REG-01 | P0 | Register valid unique email/password | 201; inactive verification state; Argon2id only; queued verification | A: test_registration_login |
| REG-02 | P0 | Duplicate normalized email, invalid/weak password, unknown field | Rejected; no duplicate account or unsafe field persisted | A: test_registration_login |
| REG-03 | P0 | Submit staff flag or privileged field | 422; no privilege escalation | A: registration/profile tests |
| REG-04 | P0 | Simultaneous signup with same email on separate connections | One account and one accepted registration | N: test_concurrent_normalized_registration |
| VER-01 | P0 | Verify valid unexpired token | Account email verified; token consumed | A: test_login_api |
| VER-02 | P0 | Replay, expire or tamper verification token | Reject; no account-state mutation | A: test_registration_login |
| VER-03 | P1 | Request repeated verification mail | Cooldown, bounded requests, generic response | A: verification tests; re-audit limits |
| PWD-01 | P0 | Verified email + correct password | 200; access token, CSRF and HttpOnly refresh cookie | A: test_login_api |
| PWD-02 | P0 | Unknown email, wrong password, disabled user | Equivalent 401; no credentials | A: test_login_api |
| PWD-03 | P0 | Correct password, unverified email | 403; no session | A: test_login_api |
| PWD-04 | P0 | Mobile-only account with valid verified number/password | 200; shared session and token contract | A: test_mobile_password |
| PWD-05 | P0 | Wrong/unknown mobile, disabled/unverified/no password | Generic 401; no session | A: test_mobile_password |
| PWD-06 | P0 | Password or identity changes during Argon2 verification | Recheck account/version/hash; reject stale proof | N: test_login_rejects_stale_password_proof |
| PWD-07 | P0 | Distributed guessing across different IPs and identifiers | Account-aware throttle and ingress limits | P |
| SES-01 | P0 | Issue credentials and inspect database | Hashed refresh/CSRF only; signed short-lived access | A: test_login_api; N: test_identity_concurrency |
| SES-02 | P0 | Refresh with valid cookie + CSRF | Rotate secret; consume previous credential | A: test_login_api |
| SES-03 | P0 | Refresh without cookie or with invalid CSRF | 401/403; no rotation | A: test_login_api |
| SES-04 | P0 | Replay original refresh secret after rotation | Reject and revoke whole device, including replacement | A: test_login_api |
| SES-05 | P0 | Two simultaneous refreshes of same credential | One rotation; replay revokes device; no usable replacement | A: test_refresh_race[refresh] |
| SES-06 | P0 | Refresh and logout compete | Logout wins final state; no usable token/session | A: test_refresh_race[logout] |
| SES-07 | P0 | Expired/revoked session, disabled account, stale auth version | Access rejected | A: test_auth_state_rejections |
| SES-08 | P0 | JWT tampering, wrong issuer/audience/kid, expiry, malformed claims | Reject; no authentication | N: test_identity_jwt_security |
| SES-09 | P0 | JWT signing failure inside OTP or initial issuance | Roll back session/proof mutation | A: test_email_otp; test_registration_login |
| SES-10 | P0 | Account A attempts access to B's session | 401; no cross-account access | A: test_identity_database_constraints |
| SES-11 | P1 | Logout valid, duplicate, unknown cookie | 204; revoke device; clear cookie | A: test_logout_api |
| SES-12 | P0 | Logout missing/wrong CSRF | 403; existing session unchanged | A: test_logout_api |
| PRO-01 | P1 | Read and update own names | 200; safe public fields only | A: test_profile_change_password_api |
| PRO-02 | P0 | Change email/mobile/staff/auth version through profile | 422; immutable sensitive attributes | A: profile tests; expand matrix |
| PRO-03 | P0 | Missing, invalid or revoked bearer token | 401; no changes | A: test_profile_change_password_api |
| REC-01 | P0 | Forgot password valid vs unknown account | Generic 202; eligible outbox only | A: reset password tests |
| REC-02 | P0 | Reset expired/invalid/replayed token | 400; no password change | A: test_reset_password_api |
| REC-03 | P0 | Reset valid token with strong confirmed password | New Argon2id hash; all sessions revoked; old token unusable | A: test_reset_password_api |
| REC-04 | P0 | Concurrent reset, login and refresh | No stale credential accepted; consistent auth version | P |
| REC-05 | P0 | Authenticated password change and incorrect/weak/unchanged inputs | Revoke all sessions only on valid change | A: profile and mobile password tests |
| REC-06 | P0 | Mobile-only recovery and initial password setup | Proof-bound, one-time flow; revocation | P: feature pending |
| OTP-01 | P0 | Request email/mobile OTP for verified user | 202; six digits in encrypted queue, HMAC in DB | A: test_email_otp, test_mobile_otp |
| OTP-02 | P0 | Request for unknown/ineligible user | Same response shape; no delivery | A: OTP tests |
| OTP-03 | P0 | OTP wrong, five guesses, expired, consumed | Generic 401; durable attempts; no session | A: email OTP; A: test_mobile_otp_boundaries |
| OTP-04 | P0 | Resend cooldown, hourly cap, superseded challenge | No extra delivery; old code rejected | A: email OTP; A: test_mobile_otp_boundaries |
| OTP-05 | P0 | Correct OTP, account version changed or disabled | Reject; no session | A: test_mobile_otp_boundaries (mobile); P: email regression |
| OTP-06 | P0 | Concurrent valid OTP verification | Exactly one success; no duplicate session | A: test_concurrent_mobile_otp; P: email race |
| OTP-07 | P0 | OTP signup, mobile enrollment and linking | No auto-activation without ownership proof | P: feature pending |
| OAUTH-01 | P0 | Start Google OAuth | Trusted URL; random state/nonce; PKCE S256 | A: test_social_proof, test_google_transport |
| OAUTH-02 | P0 | Wrong browser, wrong provider, expired state, replay | Reject; no code exchange | A: test_oauth_transactions |
| OAUTH-03 | P0 | Two consumers of same OAuth state | One success; encrypted verifier erased | A: test_oauth_state_race |
| OAUTH-04 | P0 | Wrong signature/issuer/audience/nonce/expiry/subject | Reject provider proof | A: test_social_proof; Apple unit tests |
| OAUTH-05 | P0 | Google email matches unlinked local account | No automatic linking or login | A: test_google_auth |
| OAUTH-06 | P0 | Link with current local password and valid provider proof | Unique provider subject bound to local user | A: test_google_auth |
| OAUTH-07 | P0 | Wrong local password or wrong flow intent | Reject; no account link | A: test_google_auth |
| OAUTH-08 | P0 | Link after logout/password change or duplicate provider subject | Reject; no takeover or duplicates | P |
| OAUTH-09 | P0 | Apple client secret ES256 and signed claims | Short-lived correct claims; invalid proof rejected | A: test_apple (primitive only) |
| OAUTH-10 | P0 | Apple form_post callback + explicit account linking | Browser proof, one-time state and session rules | P: implementation pending |
| OAUTH-11 | P0 | GitHub code exchange, provider ID, explicit linking | Trusted identity; never auto-link by email | P: implementation pending |
| OAUTH-12 | P0 | OAuth unlink, provider outage and key rotation | No orphaning account, no bypass, safe failure | P |
| FLAG-01 | P0 | Disable individual auth method | Route absent and direct service rejects | A: test_auth_features and provider config tests |
| FLAG-02 | P0 | Enable unsupported provider or omit required secrets | Fail startup | A: config tests |
| FLAG-03 | P1 | Disable signup only | Existing login/refresh/recovery still available | A: test_auth_features |
| FLAG-04 | P1 | All supported method combinations | Correct OpenAPI; no unwanted access | P: exhaustive configuration matrix |
| DB-01 | P0 | Fresh upgrade and Alembic check | All models/migrations aligned | A: CI and test_model_initialization |
| DB-02 | P0 | Duplicate provider subject/account provider, no identifiers | DB constraint rejects write | A: test_identity_database_constraints |
| DB-03 | P0 | Upgrade from production-like previous schema and downgrade | Data preserved; reversible where supported | P |
| JOB-01 | P0 | Email/SMS worker normal delivery | Encrypted payload delivered via injected sender | A: email/mobile OTP tests |
| JOB-02 | P0 | Failed delivery, retries, lease expiry, duplicate worker claims | Bounded retries; stale worker cannot overwrite lease | P: extend existing worker tests |
| JOB-03 | P0 | Expired/consumed challenge and stale queue payload | No valid login proof; clear terminal secrets | P: expand worker tests |
| JOB-04 | P1 | Cleanup expired OTP/state/rate buckets | Bounded, safe, idempotent cleanup | P: feature pending |
| SEC-01 | P0 | Abuse public auth endpoints beyond IP quota | 429 and Retry-After | A: rate-limit tests |
| SEC-02 | P0 | Distributed guesses, spoofed forwarded headers | Trusted ingress and account-level limits | P |
| SEC-03 | P0 | Staff privilege checks and ordinary-user denial | Server-side least privilege, stronger staff authentication | P: RBAC/MFA pending |
| SEC-04 | P0 | Secrets in responses, log records, exception payloads | No plaintext credential/OTP or provider token leaks | P: targeted log/redaction tests |
| LIVE-01 | P0 | Real Google, Apple, GitHub registered callbacks | Live consent, exchange, verification and logout | L |
| LIVE-02 | P0 | Real SMTP/SMS, deployed worker and ingress | Deliver safely, expiry and provider failures handled | L |
| LIVE-03 | P1 | Browser end-to-end across supported environments | Correct cookies, redirects and frontend state | L: frontend wiring/staging |

## Execution

CI runs the entire pytest suite with statement/branch coverage for
`engipilot_ai.modules.identity` and uploads JUnit and coverage XML.
Separate-connection race tests use committed synthetic fixtures only when
APP_ENV=test; cleanup deletes only their own uniquely generated records.
Unit tests never require external credentials. HTTP integration tests use
ASGITransport with real PostgreSQL and injected provider transports.
Real RSA keys in the race tests are ephemeral test keys; no production key use.

Do not treat coverage percentage as proof of absence of bugs. Require every P0
case to have actual automated or authorized staging evidence, document P1/P2
exceptions, and re-run the full matrix after provider and policy changes.

## Baseline CI evidence

Commit c7053cbdf8585baea7d2884ad5008b69738c341c: [CI run 46439969850](https://github.com/nabeelahmdd/engipilot-ai/actions/runs/46439969850), 119 passed, 6 warnings, 79% combined statement/branch coverage. JUnit and XML report artifact uploaded. This is a historical baseline, not proof that the subsequent commit passed.

Commit d6af94245d4c4797189ecf86cb296a60b05a952e: [CI run 46440718817](https://github.com/nabeelahmdd/engipilot-ai/actions/runs/46440718817), 127 passed, 6 warnings, 80% combined statement/branch coverage; all jobs green. New JWT and password race cases require fresh CI.

Exact head 415c15c5de33c715d9ed38098bb3c18c9a92fbb6: CI run 46442223785 passed, 158 tests, 6 warnings, 81% combined identity coverage. Apple fixed-origin token exchange and JWKS transport added with offline tests; callback, configuration and linking remain pending. Apple stays disabled.

### ENG-017 planned registration-specific cases

| ID | Priority | Scenario | Expected result | Status |
|---|---|---|---|---|
| OTP-S01 | P0 | New email/mobile requests signup code | No user row; encrypted signup-purpose code only | N: foundation |
| OTP-S02 | P0 | Verify new identifier with correct code | Verified non-staff user, session and consumed proof in one transaction | N: foundation |
| OTP-S03 | P0 | Existing unverified/verified account or signup race | Generic rejection; no overwrite or activation | N: foundation |
| OTP-S04 | P0 | Wrong code, exhaustion, expiry, replay, cross-purpose proof | No account/session; attempt counter durable | N: foundation |
| OTP-S05 | P0 | Concurrent requests and verify operations | Bounded sends; only one account/session | P: race tests |
| OTP-S06 | P0 | Delivery retries, worker disabled or expired challenge | Bounded encrypted queue; no stale code accepted | P: worker integration |
| OTP-S07 | P0 | Signup disabled or provider disabled | Route absent, service rejects before DB operations | P: API tests |

### ENG-018 RBAC cases

| ID | Priority | Scenario | Expected result | Status |
|---|---|---|---|---|
| RBAC-01 | P0 | Valid session, no grants or staff flag only | Denied | A: test_live_permissions, CI 46658692639 |
| RBAC-02 | P0 | Grant and revoke permission, same session | Live allow then deny | N: test_trusted_provisioning |
| RBAC-03 | P0 | Duplicate grant or revoke | Idempotent, audit only changes | N: test_trusted_provisioning |
| RBAC-04 | P0 | Cross-user, invalid session and unknown permission | Deny | A: test_live_permissions |
| RBAC-05 | P0 | Provisioning failure or rollback | No partial grant or audit | N: test_trusted_provisioning |
| RBAC-06 | P0 | Concurrent provisioning and endpoint access | Serialized writes; live check; endpoint-specific TOCTOU controls | P |
| RBAC-07 | P0 | Untrusted request attempts role promotion | No public mutation route; host admin trust boundary | P: API test |
| RBAC-08 | P0 | Admin MFA and trusted operator attribution | Host authorization and operational controls | P |
