# PLT-002 — Organizations and RBAC

Django owns business identity and tenant data. One organizations app contains
Organization, Store, OrganizationMembership, StoreMembership, Role, Permission,
RolePermission and Invitation. No changes to accounts.User, FastAPI or React.

## Boundaries

Organization is the tenant. Organization slug is globally unique and lowercase;
store code is canonical uppercase and unique per organization. Memberships
reference users and are unique per organization; store memberships reference
that membership and a store. The explicit organization column is constrained
with PostgreSQL composite foreign keys for store memberships and invitations.
Ordinary Django FKs and PROTECT keep referenced business history intact.
Raw SQL composite constraints are intentionally outside Django migration state;
their migration has explicit reverse SQL. PostgreSQL is required.

Model full_clean validates role scope and matching tenants, but Django ORM save
does not implicitly call full_clean. Future write services must call validation
and enforce effective permissions, active organization/store/membership states,
owner retention, role-assignment authority and subscription entitlements within
transactions. No actual authorization service is shipped in this slice.
Direct role-scope changes must be prohibited by future administrative services.

## System roles

OWNER and ORG_ADMIN have all current organization/store/staff/role permission
codes. ORG_MEMBER has organization.read only; it confers no automatic store
access. STORE_MANAGER has store read/update and scoped staff/role permissions.
CASHIER, INVENTORY_CLERK and STORE_VIEWER only have store.read until their
business modules add permissions. Owner transfer is a separate operation,
not an ordinary role assignment. Future API checks must restrict ORG_ADMIN
from modifying ownership and STORE_MANAGER from assigning organization roles
or privileges outside their authority.

The seed data migration freezes the role/grant list and is idempotent. Reverse
is intentionally a no-op to avoid deleting roles referenced by memberships;
rolling back the initial schema drops these tables.

## Invitations

Exactly one email or E.164 mobile recipient, digest only (lowercase SHA-256
hex), expiry, issuer, optional store and accepted state fields. Owner role
cannot be invited via model validation. Future invitation services must
generate high-entropy tokens, validate verified recipient identity, apply
rate limits, enforce expiry and accept under a row lock only once. The schema
does not implement token generation, acceptance or delivery.

Store/organization country and currency use ISO-shaped codes (not an exhaustive
country/currency registry); timezone uses IANA zoneinfo validation. Store
timezone defaults to UTC; later onboarding can explicitly copy organization
defaults. No industry assumptions or inventory logic are introduced.

Verification: make django-test-db-up && make django-check. CI evidence is
available on the PR. The final review must precede merging.
