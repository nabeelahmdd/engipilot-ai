# PLT-009B2 — Email registration and recovery

Disabled by default. Both registration and password recovery use 256-bit
random URL-safe tokens delivered by email, not numeric SMS OTPs. Only
SHA-256 digests are persisted. Tokens expire in 15 minutes and are purpose
bound and consumed once under a row lock. Passwords are chosen only after
email possession is demonstrated. Existing accounts (including unverified
accounts) cannot be claimed through registration. No automatic sign-in.
Recovery requires an active verified non-platform-admin account and binds
the proof to the user's authentication version and current email. Successful
reset increments auth_version and invalidates earlier recovery proofs and
web sessions; password changes must follow the same version policy.

All four endpoints require CSRF and bounded JSON requests. Request responses
are generic, recipient budgets shared, and direct-peer IP budgets enforced
using the existing database counters. Email delivery is synchronous in this
slice: response-time differences can still reveal eligibility. Before public
activation, deploy an asynchronous delivery queue with enumeration-resistant
response handling, upstream abuse controls, monitoring and configured SMTP.
Production SMTP requires explicit host, user, password, sender, TLS and timeout.
No raw tokens returned from APIs or logged. Purge expired proof rows with
purge_identity_challenges; schedule both identity maintenance commands.
Mobile verification, JWT credentials, invitation acceptance, and UI cutover
remain separate work. No change to existing FastAPI or React authentication.
