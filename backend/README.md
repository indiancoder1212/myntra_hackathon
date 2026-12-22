# AUDEGENCY Backend

FastAPI + PostgreSQL backend for the AUDEGENCY fashion discovery and styling platform.

## Local setup

Requirements: Python 3.12+, Docker Desktop/Engine with Compose, and Git.

From the repository root:

```bash
docker compose up -d db
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
cp .env.example .env
python -m pip install --upgrade pip
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

On Windows PowerShell, use `Copy-Item .env.example .env` if `cp` is unavailable.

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
- Orders: checkout creates an unpaid order and internal payment-intent record; stock is checked but not reserved until a verified payment workflow exists.
- Style Studio: create, edit and delete drafts; add catalog items; publish; read outfit details.
- Community: feed, create posts, like/unlike, comment/list/delete comments, save posts, follow/unfollow users.
- Creator Studio: creator application, dashboard, creator ledger and owned outfits.
- Smart Fit: create/update/delete fit profiles and generate transparent size-match baseline suggestions.
- Subscriptions: list active plans and create pending subscription/payment-intent records.
- Notifications: list notifications and mark them read.

All user-owned resources are scoped to the authenticated user. Checkout does not trust client-submitted prices; it reads active variant prices from the database.

## Integration boundaries

The payment endpoints currently create internal pending records only. They do not create Razorpay orders, collect money, verify webhooks, activate subscriptions, complete paid outfit purchases, or execute creator payouts. These actions must only be enabled after provider credentials are configured, webhook signatures are verified against the raw request body, events are processed idempotently, and end-to-end payment tests pass.

Media URLs are stored as references; an object-storage upload/signing integration is not included. Email verification, password-reset delivery, external seller onboarding, and production moderation tooling also require external service or admin workflows.

Smart Fit currently provides a transparent size-match baseline, not a trained AI/ML model or guaranteed fit prediction. Product size charts and seller-specific fit data remain authoritative.

## Production security

Production startup rejects the development JWT secret, short JWT secrets, wildcard CORS origins, and debug mode. Set a unique random `JWT_SECRET_KEY`, production database credentials, and exact frontend origins in the deployment environment. Never commit `.env` or provider secrets.

## Quality checks

Run migrations from `backend` with `alembic upgrade head`. Run `ruff check app tests` and `pytest`. Review generated migrations before applying them.
