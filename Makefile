.PHONY: bootstrap api web db-up db-down test-db-up lint test check images

bootstrap:
	bash scripts/bootstrap.sh

api:
	uv run --locked uvicorn engipilot_ai.main:app --reload --host 127.0.0.1 --port 8000

web:
	cd apps/web && npm run dev

db-up:
	docker compose up -d postgres

db-down:
	docker compose down

lint:
	uv run --locked ruff check .
	uv run --locked ruff format --check .
	uv run --locked mypy src
	cd apps/web && npm run lint

test-db-up:
	docker compose --profile test up -d --wait postgres-test
	APP_ENV=test DATABASE_URL=postgresql+asyncpg://engipilot:test_only@127.0.0.1:5435/engipilot_test uv run --locked alembic upgrade head

test:
	uv run --locked pytest -q

check:
	bash scripts/check.sh

images:
	docker build -f Dockerfile.api -t engipilot-api:local .
	docker build -f Dockerfile.web -t engipilot-web:local .


.PHONY: fix

fix:
	uv run --locked ruff format .
	uv run --locked ruff check --fix .
	uv run --locked ruff format .


.PHONY: email-worker email-once

email-worker:
	uv run --locked python -m engipilot_ai.modules.identity.services.email_dispatcher --loop

email-once:
	uv run --locked python -m engipilot_ai.modules.identity.services.email_dispatcher


.PHONY: signup-otp-worker

signup-otp-worker:
	uv run --locked python -m engipilot_ai.modules.identity.services.signup_otp_worker

.PHONY: django-install django-db-up django-migrate django-api django-test-db-up django-test django-check

django-install:
	cd apps/backend && uv sync --locked

django-db-up:
	docker compose --profile django up -d --wait django-postgres

django-migrate:
	cd apps/backend && uv run --locked python manage.py migrate

django-api:
	cd apps/backend && uv run --locked python manage.py runserver 127.0.0.1:8001

django-test-db-up:
	docker compose --profile django-test up -d --wait django-postgres-test

django-test:
	cd apps/backend && DJANGO_ENV=test uv run --locked pytest -q

django-check:
	cd apps/backend && uv run --locked ruff check .
	cd apps/backend && uv run --locked ruff format --check .
	cd apps/backend && DJANGO_ENV=test uv run --locked mypy config modules
	cd apps/backend && DJANGO_ENV=test uv run --locked python manage.py check
	cd apps/backend && DJANGO_ENV=test uv run --locked python manage.py makemigrations --check --dry-run
	$(MAKE) django-test
