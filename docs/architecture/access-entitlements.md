# PLT-009A — Shared authorization and entitlement decisions

Authorization resolves an active user, active organization and active membership
using public organization/store UUIDs. Owner and organization admin roles may
exercise their granted permissions within any active store in their organization.
Other organization members require an active membership for the requested store
and use that store role's permissions. Store roles never authorize organization
scope. Unknown permission denies. No Django staff or superuser bypass. Suspended,
archived or foreign scopes are hidden. Fresh authorization is evaluated per
operation; an AccessScope is a value object, not a permanent authorization token.

Entitlements evaluate an active or unexpired trial subscription at an aware UTC
instant within the current period. Missing, disabled, invalid type/reset, expired
and past-due subscriptions deny. No past-due grace policy is assumed. Existing
subscriptions may retain retired plan versions. Null enabled limits mean unlimited;
zero means zero. Capacity decisions require the caller to acquire authoritative
resource/usage locks and count in the same transaction; this helper alone does
not enforce a concurrent cap. No usage increment or external billing execution.

These functions are shared service building blocks, not public HTTP endpoints.
Domain services must still validate object scope, state, field-level permissions,
resource limits and transactional invariants. Authentication APIs, token/session
management, role mutation, invitation acceptance, locking against authorization
revocation, actual quota consumption and API error mapping remain subsequent work.
