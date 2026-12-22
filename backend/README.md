# AUDEGENCY Backend

FastAPI + PostgreSQL backend for the AUDEGENCY fashion discovery and styling platform.

## Local setup

Requirements: Python 3.12+, Docker Desktop/Engine with Compose, and Git.

From the repository root, first create the Compose environment file and start PostgreSQL:

```bash
cp .env.example .env
docker compose config
docker compose up -d db
docker compose ps
```

Then from `backend/`:

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
cp .env.example .env
python -m pip install --upgrade pip
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

On Windows PowerShell, use `Copy-Item .env.example .env` if `cp` is unavailable.

The repository-root `.env` supplies Docker Compose interpolation values. `backend/.env` supplies FastAPI settings. If you customize PostgreSQL name, user, password or port, update `DATABASE_URL` in `backend/.env` to match. The Compose port is bound to `127.0.0.1` for local development.

## API documentation

- `GET /` — service information
- `GET /api/v1/health/live` — liveness
- `GET /api/v1/health/ready` — database readiness
- `/docs` — OpenAPI UI outside production

## Implemented API areas

- Authentication: register, login, refresh-token rotation, logout, current user.
- Catalog: categories, paginated product search and filters, product detail.
- Styling: deterministic catalog-based stylist recommendations; no external AI key or provider call.
- Profile and addresses: read/update profile; address create/list/update/delete with ownership checks.
- Cart and wishlist: add/update/remove items and read current user collections.
- Orders: checkout creates an unpaid order and internal placeholder payment record; stock is checked but not reserved.
- Style Studio: create, edit and delete drafts; add catalog items; publish; read outfit details.
- Community: feed, create posts, like/unlike, comment/list/delete comments, save posts, follow/unfollow users.
- Creator Studio: creator application, dashboard, creator ledger and owned outfits.
- Smart Fit: create/update/delete fit profiles and generate transparent size-match baseline suggestions.
- Subscriptions: list active plans and create pending subscription records; entitlements are not activated.
- Notifications: list notifications and mark them read.

All user-owned resources are scoped to the authenticated user. Checkout does not trust client-submitted prices; it reads active variant prices from the database.

## Hackathon payment boundary

No payment-provider integration is required for the hackathon. Checkout creates an unpaid pending order and an internal placeholder record only. It does not create a Razorpay order, collect money, verify webhooks, activate subscriptions, complete paid outfit purchases or execute creator payouts. Do not describe a pending record as a successful payment.

## Other integration boundaries

Media URLs are stored as references; object-storage upload/signing is not included. Email verification, password-reset delivery, external seller onboarding and production moderation tooling also require external service or admin workflows.

Smart Fit currently provides a transparent size-match baseline, not a trained AI/ML model or guaranteed fit prediction. Video-based measurement, avatar creation and virtual try-on are not implemented. Product size charts and seller-specific fit data remain authoritative.

Premium outfit access is represented in the data model, but full entitlement checks and paid outfit purchase flows are not implemented.

## Production security

Production startup rejects the development JWT secret, short JWT secrets, wildcard CORS origins and debug mode. Set a unique random `JWT_SECRET_KEY`, production database credentials and exact frontend origins in the deployment environment. Never commit `.env` or provider secrets.

## Quality checks

Run migrations from `backend/` with `alembic upgrade head`. Run `ruff check app tests` and `pytest`. Review generated migrations before applying them.

## Build and run the API container

The backend includes a Dockerfile. Build it from the `backend/` directory:

```bash
docker build -t audegency-api:local .
```

Run PostgreSQL separately (the repository-root Compose file starts only the development database), then provide the API container with its runtime environment:

```bash
docker run --rm -p 8000:8000 \
  -e ENVIRONMENT=production \
  -e DEBUG=false \
  -e DATABASE_URL="postgresql+asyncpg://USER:PASSWORD@HOST:5432/DBNAME" \
  -e JWT_SECRET_KEY="REPLACE_WITH_A_UNIQUE_RANDOM_SECRET_OF_AT_LEAST_32_CHARACTERS" \
  -e CORS_ORIGINS='["https://YOUR-FRONTEND-DOMAIN"]' \
  audegency-api:local
```

Before starting the API for the first time or after deploying a schema change, run migrations as a one-off release step using the same image and database environment:

```bash
docker run --rm --entrypoint alembic \
  -e ENVIRONMENT=production \
  -e DEBUG=false \
  -e DATABASE_URL="postgresql+asyncpg://USER:PASSWORD@HOST:5432/DBNAME" \
  -e JWT_SECRET_KEY="REPLACE_WITH_A_UNIQUE_RANDOM_SECRET_OF_AT_LEAST_32_CHARACTERS" \
  -e CORS_ORIGINS='["https://YOUR-FRONTEND-DOMAIN"]' \
  audegency-api:local upgrade head
```

Do not run migrations independently in every API replica. Use a single release/migration job, then start or roll out the API instances. Use a managed PostgreSQL service for a public deployment; the local Compose database is for development and is not a production database backup or high-availability setup.

The frontend is deployed separately as a static Vite site. Set its build-time `VITE_API_BASE_URL` to the public API base URL ending in `/api/v1`. The API must allow the exact frontend origin in `CORS_ORIGINS`. Do not put database credentials or JWT secrets in frontend `VITE_*` variables.

The API image exposes port 8000 and runs as a non-root user. It does not automatically run migrations at container startup.