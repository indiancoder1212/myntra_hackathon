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

- Authentication: register, login, refresh, logout, current user.
- Catalog: categories, paginated product search and filters, product detail.
- Profile and addresses: read/update profile; address create/list/update/delete with ownership checks.
- Cart and wishlist: add/remove items and read current user collections.
- Orders: checkout from cart with address ownership validation, stock availability checks and reservation, order history/detail.
- Style Studio: create outfits, add catalog items, publish outfits.
- Community: publish posts, like/unlike, comment, public feed.
- Creator Studio: apply for creator status and read creator ledger/dashboard.
- Smart Fit: save fit profiles and generate transparent size-match baseline suggestions.
- Subscriptions: list active plans and create pending subscription/payment-intent records.
- Notifications: list notifications and mark them read.

All user-owned resources are scoped to the authenticated user. The API does not trust client-submitted prices during checkout; prices are read from active product variants.

## Important integration boundaries

The current payment endpoints create internal Razorpay-oriented payment-intent records only. They do not create a Razorpay order, collect money, verify a Razorpay webhook, activate subscription entitlements, or execute creator payouts. Those operations must only be enabled after provider credentials are configured, webhook signatures are verified against the raw request body, events are processed idempotently, and test-mode end-to-end checks pass.

Smart Fit currently provides a transparent size-match baseline, not a trained AI/ML model or a guaranteed fit prediction. Product size charts and seller-specific fit data are still authoritative.

Community moderation currently has the underlying schema but does not yet include an admin review queue, reporting workflow, or automated content moderation. Do not describe these as implemented.

## Database and quality checks

Run migrations from `backend` with `alembic upgrade head`. Review generated migrations before applying them. Run `ruff check app tests` and `pytest`. Do not commit `.env`, credentials, or payment secrets. Production must use a unique JWT secret and production database credentials.
