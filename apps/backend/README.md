# Inventory platform — Django backend

PLT-001 introduces only core and accounts, using a single config/settings.py.
Django will own application identity and business data; the existing FastAPI
service and React frontend are preserved and not switched over in this slice.
No public endpoints, RBAC, subscriptions or inventory features are exposed yet.

From the repository root:

1. Run make django-install.
2. Copy apps/backend/.env.example to apps/backend/.env and set a unique
   DJANGO_SECRET_KEY (generate locally with Python secrets.token_urlsafe(64)).
3. Run make django-db-up, make django-migrate, then make django-api.
4. Run make django-test-db-up, then make django-check.

Django development runs on 8001, PostgreSQL on 5436. Tests use a separate
PostgreSQL service on 5437 and a Django-created inventory_platform_test_run
database; test settings ignore .env. CI uses its own isolated PostgreSQL.

Production requires explicit secret and database values, explicit allowed
hosts and HTTPS. Deploy behind a correctly configured trusted ingress;
proxy SSL handling, rate limiting and actual email delivery are deferred.
The email backend is intentionally in-memory because no delivery flows exist.
The User model allows nullable email/mobile, requires at least one identifier,
normalizes email, stores canonical E.164 mobile, and uses Django's real
permissions. Business roles will belong to memberships, not is_staff.
No old client code or data has been copied.
