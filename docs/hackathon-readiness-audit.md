# AUDEGENCY Hackathon Readiness Audit

Audit baseline: `main` at `8071aa68983f3bb6d1a619fddc378f3c8c044bd9`.

## Scope

The review covers the React/Vite frontend, FastAPI routes, PostgreSQL models and Alembic migrations, authentication, ownership checks, cart and checkout behavior, outfit/community lifecycle, local developer setup, Docker Compose and CI.

The project is a hackathon prototype. Real payment collection, payment-provider SDK integration, verified payment webhooks, subscription activation through payment, creator revenue settlement and payouts are explicitly out of scope.

## Docker Compose audit

The Compose file defines a PostgreSQL database service only. This is consistent with the documented local workflow: Compose starts PostgreSQL; FastAPI runs separately with Uvicorn and Vite runs with the npm dev server. There is no backend Dockerfile, so this audit does not invent an untested API container.

### Review findings

| Area | Baseline observation | Audit action |
|---|---|---|
| Service topology | PostgreSQL only | Kept intentionally; documented that API/frontend run separately |
| Host binding | Port was published on all host interfaces | Bound published port to `127.0.0.1` |
| Password | Compose silently used a hard-coded fallback password | Require `POSTGRES_PASSWORD` from root `.env`; provide a development-only example |
| Container name | Fixed `container_name` could collide across project copies | Removed fixed container name |
| Health check | `pg_isready` existed, but had no startup grace period | Retained user/database-aware check; added start period and retries |
| Persistence | Named volume was configured | Kept named volume; documented safe stop vs destructive volume removal |
| Environment files | Compose and Pydantic read different `.env` locations | Documented root `.env` for Compose and `backend/.env` for FastAPI |
| Startup order | Backend startup was not container-orchestrated | Documented explicit local startup sequence |

### Local Compose commands

From the repository root:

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

Run the frontend separately with `npm install` and `npm run dev`.

The root `.env` provides Compose interpolation values; `backend/.env` provides FastAPI settings. If database name, user, password or port is customized, keep both configurations aligned. The sample password is for local development only. Do not reuse it for a shared or deployed database.

`docker compose down` stops/removes containers but retains the named database volume. `docker compose down -v` deletes the volume and its local database contents.

## Issues fixed in this audit branch

1. **Unavailable cart lines during checkout:** the checkout query filters inactive products, variants and sellers. Previously, this could silently omit unavailable cart lines and still create a partial order. Checkout now compares matched orderable rows with all cart lines and rejects the order if any line is unavailable.
2. **Published outfit mutation:** outfit items could previously be added after publication. The endpoint now permits item changes only while the outfit is a draft.
3. **Repeated publishing:** the publish endpoint now accepts draft outfits only.
4. **Community post linking:** a post could reference an owner's draft/private outfit. A linked community outfit must now be both public and published.
5. **Checkout messaging:** frontend copy now describes the action as an unpaid demo order and explicitly says that no payment is collected and inventory is not reserved.
6. **Compose safety and clarity:** local database port binding, credential requirement, health-check startup grace, container naming and environment-file guidance have been updated.
7. **Feature documentation:** the supplied finalized feature specification has been added to `docs/AUDEGENCY_FEATURE_SPECIFICATION.md`.
8. **Smart Fit profile duplication:** saving an existing signed-in fit profile now updates it rather than creating another profile each time.
9. **Community save action:** saving a backend-backed post now calls the API instead of only changing browser-local state.
10. **Community outfit navigation:** server posts now use their actual `outfit_id`; outfit details can load published outfit data and products from the backend catalog rather than treating a post ID as an outfit ID.

## Confirmed implementation boundaries

- Stylist recommendations are deterministic catalog ranking, not generative AI or image understanding.
- Smart Fit is a basic saved-size match, not video measurement, body scanning, avatar try-on or trained fit prediction.
- Checkout creates an unpaid pending order and an internal placeholder record. It does not collect money or reserve inventory.
- Creator dashboard reads ledger data; real purchase attribution, revenue settlement and payouts are not implemented.
- Media upload/storage, video processing, email verification/recovery, admin moderation workflows, seller onboarding and full order operations are not complete.
- Premium outfit access is represented in the data model, but full subscription entitlement enforcement and paid outfit purchase flow are not implemented.
- The current backend tests are mainly route registration, request/schema contract and configuration smoke tests. They are not an end-to-end test suite for all business flows.

## Remaining audit risks / follow-up

1. Expand behavior tests for authentication, ownership isolation, cart/checkout, outfit lifecycle, community interactions and database constraints.
2. Verify migration/model parity using Alembic's check command in CI.
3. Seed repeatable demo catalog, sellers, product variants and inventory so judges can exercise the main flows from a fresh database.
4. Enforce premium access only when a real entitlement mechanism exists; until then, keep premium gating labelled as unfinished/demo behavior.
5. Community follow state, comment listing in the UI, profile statistics and creator content management still need fuller backend synchronization; some displayed metrics remain illustrative.
6. Complete report/block, moderation, media upload, admin and external seller workflows only if the hackathon judging scope requires them.

## Hackathon acceptance checklist

- [ ] Fresh clone starts PostgreSQL with the documented Compose workflow.
- [ ] Database health check becomes healthy and data survives container recreation.
- [ ] Alembic upgrades a clean database to head and model/migration parity is checked.
- [ ] Backend health and readiness endpoints respond.
- [ ] Frontend builds and can run independently.
- [ ] Register/login/refresh/logout work against PostgreSQL.
- [ ] Catalog, cart, wishlist, Style Studio and community flows work with seeded active catalog data.
- [ ] Checkout is clearly labelled as an unpaid demo order.
- [ ] No UI or documentation claims that payment, inventory reservation, creator payout or AI inference is active unless it actually is.
