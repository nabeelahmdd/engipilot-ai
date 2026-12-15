# PLT-009B1 — Verified web sessions and organization onboarding

This deliberately limited slice exposes same-origin Django JSON endpoints for
CSRF, login, current account, logout, and organization discovery/creation.
Only verified, pre-provisioned email/password accounts can log in. Public signup,
verification delivery, password reset, mobile JWT/refresh credentials, invitation
acceptance and role changes are separate milestones. Login defaults disabled
(`INVENTORY_WEB_LOGIN_ENABLED=false`). Do not enable on an internet-facing
deployment before trusted ingress, provisioning and operational controls exist.
FastAPI and React authentication are unchanged; no cutover.

Django session cookies are HttpOnly, SameSite=Lax and Secure in production.
Separate cookie names avoid collisions; use the returned masked CSRF token in
X-CSRFToken for unsafe requests, obtain a fresh token after login rotation.
Login cycles the session; logout flushes it. Middleware invalidates sessions
when the account becomes inactive/unverified or auth_version changes. All
future credential/identifier mutation services must increment auth_version and
clear verification where applicable. No auth_version mutation endpoint yet.

PostgreSQL row locks serialize fixed-window attempts for IP (10/min), normalized
email (5/15min) and onboarding account (5/hour). These count attempts, not just
failures. Counters use keyed digests and are shared across workers. REMOTE_ADDR
is the direct peer; forwarded headers are not trusted. Behind a reverse proxy,
configure trusted ingress and upstream rate limiting; otherwise the limit is
shared by proxy clients. Schedule purge_login_attempts regularly; no scheduler
added here. Bound JSON requests to 8 KiB after Django's request-body limit.
No credentials are logged or stored in attempt counters.

Tenant onboarding locks the account and creates organization + initial OWNER
membership atomically. No subscription, store or paid feature is granted by
onboarding. Existing entitlement checks deny absent subscriptions. Organization
list shows only active memberships in active organizations (initial cap 100;
pagination and store discovery follow). No tenant ID or role accepted from
request data. All mutations need CSRF and a verified session.
