# AUDEGENCY — Fashion discovery & styling

AUDEGENCY is a React + Vite and FastAPI + PostgreSQL hackathon prototype for fashion discovery, social outfit creation and styling assistance.

## Product scope

The product vision is documented in [the finalized feature specification](./docs/AUDEGENCY_FEATURE_SPECIFICATION.md). The current implementation status and known limitations are tracked in [the hackathon readiness audit](./docs/hackathon-readiness-audit.md).

Implemented prototype areas include:
- Home and searchable Explore catalog.
- Product details, wishlist and cart.
- Account registration, login and session refresh.
- Style Studio outfit drafts and publishing.
- Community feed, posts, likes, comments, saves and follows.
- Creator dashboard prototype.
- Smart Fit baseline size matching.
- Catalog-based Stylist recommendations.
- Profile, address and unpaid demo checkout records.

Some feature-specification items remain future work, including video-based measurements, virtual avatar try-on, image-understanding AI, complete premium entitlement enforcement, admin moderation, media uploads, external seller onboarding and creator revenue settlement.

## Run frontend locally

Requirements: Node.js 20+.

```bash
npm install
npm run dev
```

Build with `npm run build`.

Set `VITE_API_BASE_URL` in the repository-root `.env` if the backend is not running at `http://localhost:8000/api/v1`.

## Run backend locally

Requirements: Python 3.12+, Docker Desktop/Engine with Compose.

From the repository root, prepare the Compose environment and start PostgreSQL:

```bash
cp .env.example .env
docker compose config
docker compose up -d db
docker compose ps
```

Then from `backend/`:

```bash
cp .env.example .env
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

On Windows PowerShell, use `Copy-Item .env.example .env` instead of `cp`.

API documentation is available at `http://localhost:8000/docs` outside production. PostgreSQL is bound to localhost only by the Compose configuration. The root `.env` configures Compose; `backend/.env` configures FastAPI. Keep their database credentials aligned if you change the defaults.

To stop PostgreSQL without deleting data, run `docker compose down`. To permanently delete the local database volume, run `docker compose down -v`.

## Project structure

- `src/` — React pages, shared components, styles and API client.
- `backend/app/` — FastAPI routes, models, schemas and services.
- `backend/migrations/` — Alembic database migrations.
- `docs/` — feature specification, integration notes and audit records.

## Hackathon boundaries

No real payment collection or payment-provider integration is required for this project. Checkout creates an unpaid demo order record only. Inventory is checked but not reserved. The Stylist uses deterministic catalog ranking, and Smart Fit uses a simple size-match baseline. These limitations are intentional and are described in the backend documentation.

## Deployment outline

The repository provides a backend API Docker image definition at `backend/Dockerfile`. Build it from the backend directory with `docker build -t audegency-api .`. Deploy the API container separately from the frontend static site and PostgreSQL database. Configure the API's `ENVIRONMENT=production`, `DEBUG=false`, explicit `DATABASE_URL`, unique `JWT_SECRET_KEY` (at least 32 characters), and exact production `CORS_ORIGINS`. Configure the frontend build-time `VITE_API_BASE_URL` to the public API URL ending in `/api/v1`.

Run `alembic upgrade head` once as a release/migration job using the same backend image and database environment before rolling out API instances. Do not run migrations in every replica. See [backend deployment instructions](./backend/README.md#build-and-run-the-api-container) for the container commands. The repository-root Compose file remains a local PostgreSQL development service; it is not a complete production stack.