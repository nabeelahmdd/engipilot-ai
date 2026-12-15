# PLT-001 — Django foundation decision

Django will own accounts, organization and store permissions, subscriptions,
catalog, inventory and transactions. FastAPI remains the future workflow
service and must use authorized Django APIs. React and React Native will
consume versioned Django REST endpoints in later slices.

Use conventional config/settings.py and modules/core, modules/accounts only.
Future modules are organizations, billing, catalog, inventory, purchases,
sales, imports and analytics. Do not scaffold empty apps. Business ownership
is a membership, not a global User flag. Catalog describes products; inventory
tracks store/location/lot/serial quantities and immutable movements. Use
decimal quantity and monetary fields, configurable attributes and units in
later model slices. Never copy unauthorized former-client code or records.

PLT-001 has no authentication endpoints, tenant RBAC, rate limiter or stock
logic. These require explicit approval and tests in later slices. Keep
existing FastAPI code and tests, and do not change the React API proxy yet.
