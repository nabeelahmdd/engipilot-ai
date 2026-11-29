# CommercePilot AI

**Backend-first E-commerce & Agentic AI Engineering Capstone**

CommercePilot AI is a modular Python/FastAPI e-commerce application that will progressively add LangChain, LangGraph, MCP, RAG, multi-agent orchestration, evaluation, observability and production safety.

> **Status:** Existing FastAPI, PostgreSQL, authentication, React and CI foundations are present. The catalog, cart, orders and AI features are **planned, not implemented**.

## Our decision

Reuse the existing architecture rather than rebuilding it. The previous engineering-project-specific organization/project modules are retired in this migration; identity/authentication, SQLAlchemy, Alembic history, API, tests, React, Docker, CI and UV dependency management remain.

**Naming:** The product and user-facing branding is **CommercePilot AI**. For compatibility, the existing GitHub repo is still `nabeelahmdd/engipilot-ai` and the Python import package is still `engipilot_ai`. Technical identifiers (Python imports, JWT audience/issuer defaults, Docker names, database names and package lockfile) are intentionally retained until a coordinated rename is justified. Do not confuse them with product branding.

## Goals

1. Build a real backend: customer identity, catalog, persistent cart, inventory and **simulated** orders.
2. Provide clean, authorized domain services consumed by REST endpoints and future AI tools.
3. Implement a complete production-oriented agentic workflow with LangChain, LangGraph, MCP, RAG, memory, multi-agent and HITL.
4. Evaluate tool choice, retrieval, reasoning trajectories, latency, cost and resilience.
5. Build everything incrementally, **manually**, with `uv` and evidence-based tests.

No live payment processing, real refunds or fulfillment actions are in scope.

## Existing technology

Python 3.12, uv + locked dependencies, FastAPI, async SQLAlchemy, PostgreSQL 17, Alembic, Pydantic Settings, JWT/password/session auth utilities, React + Vite, Docker/Compose, pytest, Ruff, mypy, GitHub Actions.

## Roadmap

| Phase | Capability |
|---|---|
| M0 | Migrate branding and retire unrelated engineering domains with a guarded DB migration |
| B1 | Verify baseline, auth, tests, PostgreSQL migration and CI |
| B2 | Products, categories, pricing, inventory and search APIs |
| B3 | Customer-owned carts and transactions |
| B4 | Simulated order creation and status |
| B5 | Authorization, audits and concurrency tests |
| A1 | LangChain LLM + typed tool adapters |
| A2 | LangGraph workflow, checkpoints, HITL |
| A3 | MCP client/server |
| A4 | RAG/advanced retrieval and cited policies |
| A5 | Multi-agent supervisor, specialist handoffs |
| A6 | Memory, evals, observability, model routing, production controls |
| F | End-to-end capstone and reproducible demonstration |

Read [roadmap](docs/commercepilot/MASTER_PLAN.md), [architecture](docs/commercepilot/ARCHITECTURE.md), [status](docs/commercepilot/STATUS.md), and [handoff](docs/commercepilot/HANDOFF.md).

## Existing local setup

```bash
git clone https://github.com/nabeelahmdd/engipilot-ai.git
cd engipilot-ai
uv sync --locked
docker compose up -d postgres
uv run --locked alembic upgrade head
uv run --locked pytest -q
uv run --locked ruff check .
```

**Migration warning:** The new Alembic revision intentionally refuses to drop populated legacy organization/project tables. If it blocks, **do not clear database volumes**; inspect and back up data before deciding on the safe conversion. Existing PostgreSQL names are unchanged for compatibility.

API: `http://127.0.0.1:8000`; Web: `http://127.0.0.1:5173` using `make api` and `make web` after setup.

**Learning workflow:** one module → one explained change → tests → PR → update `docs/commercepilot/STATUS.md`. No ZIP scaffolds, no premature mass package installation.

## Identity email delivery (development)

Registration, verification resend, and password recovery queue encrypted tokens
in PostgreSQL's `identity_email_outbox` inside the same transaction as the token.
The API does **not** wait for SMTP. A separate process dispatches pending messages,
retries failures with backoff (up to five attempts), and reclaims expired worker leases.
This is **at-least-once** delivery: a crash after SMTP accepts a message can cause
a duplicate. Never treat an SMTP send as exactly-once.

1. Copy `.env.example` to `.env`; generate `EMAIL_OUTBOX_KEY` with the command
   documented there. Keep the key stable while pending encrypted emails exist.
2. Start services: `docker compose up -d postgres mailpit`.
3. Upgrade schema: `uv run --locked alembic upgrade head`. Before applying the
   guarded legacy-table migration to a populated DB, back up and review it.
4. Run API via `make api`; run worker in another terminal via `make email-worker`.
5. Register using `http://127.0.0.1:8000/docs`; inspect the captured message at
   `http://127.0.0.1:8025`. Paste the token into `POST /api/v1/auth/verify-email`.

For a one-shot manual dispatch, run `make email-once`.
When API and worker are both containerized, use `docker compose -f compose.yaml
-f compose.demo.yaml up -d --build`; the worker uses `SMTP_HOST=mailpit` and
the Docker network. The default local process uses `SMTP_HOST=127.0.0.1`.

For real SMTP, configure `SMTP_USERNAME`, `SMTP_PASSWORD`, and either
`SMTP_USE_STARTTLS=true` (commonly port 587) or `SMTP_USE_SSL=true`
(commonly port 465) in the deployment's secret store. TLS is required in
staging/production; credentials are never sent over unencrypted SMTP.
Mailpit's local inbox is not a real delivery provider. A production worker
also needs process supervision and alerting on terminally failed jobs.
