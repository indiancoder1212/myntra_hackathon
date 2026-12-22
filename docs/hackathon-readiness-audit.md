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

## Second functional-integrity pass

Reviewed the account cart, wishlist, authentication client, checkout handoff, Style Studio, Community and Creator Studio data flows.

### Issues fixed in this pass

1. **Account cart removal was local-only:** single-item removal, quantity-one removal and bulk removal now call the authenticated cart API before removing the corresponding line from the UI.
2. **Account cart quantity changes were not being persisted:** the cart now uses the existing update callback and only commits the UI change after the API confirms success.
3. **Bulk removal partial failures:** successful removals are reflected in the UI even if another selected item fails to delete, avoiding a stale line for an item already deleted by the server.
4. **Unavailable variant fallback:** signed-in add-to-cart no longer silently picks a different size or colour when the requested combination is unavailable.
5. **Preview-only products in signed-in carts:** a product without a backend product ID and active variant is now rejected with a clear message rather than entering a local-only line that cannot be checked out against the account cart.
6. **Wishlist sync failure:** optimistic wishlist changes are rolled back if the backend request fails.

### Verified behavior and remaining gaps

- Auth uses short-lived signed access tokens and opaque refresh tokens with rotation; the browser client shares a refresh promise to avoid parallel refresh races within one tab.
- Auth tokens are stored in tab-scoped session storage. This is convenient for the demo but is not equivalent to an HttpOnly secure-cookie deployment.
- Account checkout creates an unpaid pending order, converts the active cart, and does not reserve stock. The user-facing success state explicitly identifies it as an unpaid demo record.
- The frontend still contains guest/local preview experiences by design. A signed-in user must use backend-backed catalog variants for account cart checkout.
- Creator Studio still displays clearly labelled illustrative analytics and has local-only content status/delete controls for some creator content. Do not interpret the sample metrics as real engagement or earnings.
- Community feed includes sample content alongside account-backed posts; some interaction tabs and metrics are still illustrative/local. Account-backed follow, comment display and feed personalization need a further pass.
- Profile overview includes illustrative sample statistics and collections; account-backed orders, outfits and wishlist are shown in their dedicated sections.
- The repository has a production build check but no frontend component/integration test runner yet. The existing backend tests cover route contracts and basic validation more than full database-backed business workflows.

## Third functional-integrity pass — Community

### Issues fixed in this pass

1. **Liked posts did not restore after login/reload:** added an authenticated `GET /community/liked` endpoint and hydrate the user's liked post IDs when the Community page loads.
2. **Saved posts did not restore from the account:** Community now loads saved posts from `GET /community/saved` instead of relying only on browser-local state.
3. **Follow actions were local-only for account-backed posts:** Community now calls the existing follow/unfollow endpoint for account-backed creator posts and loads the signed-in user's followed profiles.
4. **Following feed compared display labels instead of account IDs:** the Following tab now filters server-backed posts using creator user IDs.
5. **Comment count remained stale after adding a comment:** the UI now refreshes the comment list and updates the visible count after a successful comment.
6. **Account feed persisted across logout:** account-backed posts and account interaction IDs are cleared/reloaded from local preview state when the user signs out.
7. **Followed accounts without profile rows were omitted:** the following endpoint now outer-joins optional profile data so every followed active account remains visible.

### Dependency audit note

The frontend CI install reported two npm dependency advisories (one moderate and one high). No forced dependency upgrade was applied during this pass because `npm audit fix --force` can introduce breaking major-version changes. The dependency tree should be inspected and upgraded deliberately in a separate change.

## Fourth functional-integrity pass — Account isolation and Creator Studio

### Issues fixed in this pass

1. **Guest/account shopping data isolation on logout:** the frontend now clears the previous account's cart and wishlist from in-memory state before guest persistence resumes. This prevents an account cart or wishlist from being copied into the browser's guest preview storage after sign-out or account switching.
2. **Creator content controls overstated backend support:** account-backed published outfits are now read-only in Creator Studio. Only account-backed drafts can be deleted through the backend API. Local preview looks retain local-only publish/archive/delete controls.
3. **Creator bio editing boundary:** the UI now identifies bio edits as local preview behavior for guest mode and directs signed-in users to the supported Profile editor rather than implying that Creator Studio bio changes are persisted.
4. **Profile analytics presentation:** hard-coded overview figures are explicitly labelled illustrative demo metrics.
5. **Smart Fit account switching:** the stored server fit-profile ID is reset when the authenticated account changes, preventing a later account from attempting to update a profile ID belonging to the previous account.

### Verified limitations

- Creator engagement, views, saves, purchases and earnings are not backed by real paid activity; the page labels these as illustrative/demo values.
- Creator payout controls do not transfer money and are intentionally unavailable.
- Profile overview activity, achievements, style preference chart and curated sample collections remain illustrative. Account orders, saved catalog products and account outfits have separate data-backed sections.
- Smart Fit is a saved preference and basic catalog matching feature, not AI body measurement or a guaranteed size prediction.

## Fifth audit pass — dependency reproducibility

### Findings

1. The repository does not track a `package-lock.json`. The frontend workflow runs `npm install`, so semver ranges can resolve to different transitive dependency versions over time. This makes hackathon builds less reproducible across developer machines and CI.
2. The frontend CI install reported one moderate and one high npm advisory. The exact affected packages and available non-breaking fixes need to be read from the npm audit report before changing versions.
3. The workflow now prints the package name, severity, direct/transitive status and npm's suggested fix availability from `npm audit --json`. This is report-only so the existing known advisories do not block unrelated build fixes.
4. No `npm audit fix --force` or unreviewed major-version upgrade was applied.

### Recommended follow-up

- Generate and commit a reviewed `package-lock.json`.
- Switch CI and local setup to `npm ci` once the lockfile is tracked.
- Confirm the React Router 7 upgrade clears the reported advisories without breaking navigation; then make the security audit a blocking CI check.
- Keep frontend dependency upgrades separate from feature changes so regressions are easy to isolate.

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


## Sixth audit pass — database-backed end-to-end journey

### Scope and test coverage added

Added `backend/tests/test_hackathon_e2e.py`, an integration test that runs against the PostgreSQL service after the CI migration step. The test creates uniquely named seller, category, product, variant and inventory fixtures, then exercises the API through an ASGI HTTP client.

The covered journey is:

1. Register a customer and authenticate with the issued access token.
2. Find the seeded product through the public catalog API.
3. Add a real product variant to the account cart and verify its quantity.
4. Save the product to the account wishlist and verify it is returned.
5. Create a shipping address and create an unpaid pending order from the cart.
6. Verify the order appears in account order history and the converted cart is empty.
7. Create an outfit draft, add a catalog product, publish it and verify published outfits cannot be edited.
8. Create a community post linked to the published outfit; add and list a comment; like and save the post; verify the liked and saved collections.
9. Register a second account and verify it cannot read the first account's order.
10. Verify refresh-token rotation, rejection of the old refresh token, and refresh-token revocation on logout.

### CI changes

- Added `pytest-asyncio` to the backend test dependencies.
- Configured pytest's asyncio mode.
- The existing backend workflow already starts PostgreSQL, waits for its health check, applies Alembic migrations and checks migration/model parity before running pytest. The new journey test therefore runs against a migrated PostgreSQL database in CI rather than a mocked repository.

### Verification status

The integration test has been added to the audit branch. Its actual pass/fail result must be taken from the GitHub Actions run for this branch/PR; source inspection alone is not treated as a successful runtime test.

### Docker Compose review confirmation

The current `docker-compose.yml` was re-read during this pass. It contains a PostgreSQL 17 Alpine service, requires a root `.env` password instead of silently choosing a password, binds the published database port to `127.0.0.1`, persists data in the named `audegency_postgres_data` volume, and uses a database/user-aware `pg_isready` health check with a start period, retry interval and bounded timeout. Compose validation is separately enforced by `.github/workflows/compose-check.yml` using the checked-in development example environment file.

### Boundaries retained

- Checkout remains an unpaid pending-order demonstration. The test verifies that payment is not collected; no payment-provider integration was added.
- Inventory is checked for availability but is not reserved.
- This test does not establish production readiness, payment correctness, browser-level UI correctness, media upload behavior, or full creator revenue/payout functionality.


## Seventh audit pass — frontend/backend interaction integrity

### Integration defects corrected

1. **Product variant selection:** product detail pages now derive colour choices from the selected product's actual backend variants and selected size, rather than assuming every product has the same five colours. Changing products resets the selected size, colour, quantity and gallery state.
2. **Reliable add-to-cart result:** the shared add-to-cart function now returns a success/failure result. The product page waits for the backend request before navigating on “Buy Now”, and does not navigate when the variant is unavailable or the request fails.
3. **Outfit add-to-cart variant matching:** the “As shown” colour used by outfit detail pages is now treated as an unspecified colour when selecting a real backend variant. “Add Entire Outfit” waits for the individual results and reports full or partial success instead of claiming every item was added.
4. **Account cart totals:** signed-in cart totals now use the same zero delivery fee and zero platform fee shown by account checkout. Coupon discounts are restricted to the local guest preview because the backend order endpoint does not accept or calculate coupon codes.
5. **Account checkout selection:** the account cart no longer offers partial-item selection because the current backend checkout endpoint converts the entire account cart into one order. The checkout action also guards against an incomplete selection state.

### Integration boundaries found during review

- Explore currently filters the first 100 catalog products already loaded by the frontend; it does not request every filter/search change from the backend or page through the full server catalog. This is a known scale and completeness limitation, not a server-side catalog API defect.
- Product detail reviews, delivery/return copy and FAQs are sample content; there is no review or returns workflow connected to the backend.
- Outfit detail likes, follows, saves and comments are local preview interactions. The Community page has account-backed like/save/follow/comment endpoints, but those outfit-detail controls have not yet been connected to them.
- Community trending creator discovery and challenge participation remain preview controls because the current UI uses sample creator/challenge data.
- Creator payout requests, profile sharing, sample activity/achievement metrics and social sharing are not real backend operations. The UI messages identify several of these as preview or unavailable behavior.
- Smart Fit stores account preferences and requests deterministic baseline catalog matches; it is not an AI inference service or guaranteed size recommendation.

### Validation

- The changes are checked by the frontend production-build workflow on the audit pull request.
- The backend-backed user journey remains covered by the PostgreSQL integration test added in Pass 6.
- No payment provider, paid subscription activation, creator payout or stock reservation has been introduced.

### Next integration work

- If the hackathon catalog contains more than 100 products, connect Explore filters/search/pagination to the catalog API rather than filtering only the first frontend-loaded page.
- Connect outfit detail social controls to the same account-backed community APIs, or label them as local preview controls consistently.
- Keep the remaining sample creator, challenge, reviews, profile metrics and share actions explicitly identified as demo behavior.


## Eighth audit pass — security and data integrity

### Security controls confirmed

- Passwords are hashed using the recommended Argon2 configuration from `pwdlib`; plaintext passwords are not stored.
- Access tokens are signed with HS256 and have a short configured lifetime. Refresh tokens are high-entropy opaque values; only SHA-256 hashes are stored in the database.
- Refresh-token rotation revokes the previous session token, and logout revokes the supplied refresh token for the authenticated account.
- Authenticated API dependencies validate token type, resolve the user from the database and reject inactive accounts.
- Ownership filters are present for account addresses, orders, cart lines, fit profiles, editable outfits, creator dashboards and user-owned comments.
- Database constraints cover key status enums, nonnegative financial totals, positive cart quantities, unique cart variants, single active cart per user, inventory nonnegative quantities, unique social interactions and no self-follow.
- Production configuration already rejects the development JWT secret, short JWT secrets, wildcard CORS and debug mode.

### Fixes made in this pass

1. Access-token decoding now requires the `sub`, `type`, `iat` and `exp` claims instead of accepting a signed token with omitted standard claims.
2. Production settings now require an explicit `DATABASE_URL`; the local development database URL can no longer be used accidentally with `ENVIRONMENT=production`.
3. Cart item creation now verifies the product variant, parent product and seller are all active. Suspended sellers and inactive products can no longer be added to a user's account cart.
4. Added security tests for access-token round-trip, required expiry and token-type validation, plus a production database configuration test.
5. Extended the PostgreSQL-backed end-to-end journey to verify that inactive products and suspended sellers are rejected by cart creation.

### Remaining security and integrity limitations

- Login and registration endpoints do not yet have rate limiting or abuse throttling. This is a known hardening requirement before public production exposure.
- Access tokens remain valid until their short expiry even after logout; logout revokes refresh tokens but there is no access-token denylist.
- Email verification, password reset/recovery, MFA, moderation/reporting and administrative account controls are not implemented.
- No payment provider or verified webhook is configured. Payment-intent rows remain internal pending records; no paid state, refund or payout is processed.
- Checkout checks available stock but does not reserve or decrement inventory because the prototype has no payment/fulfilment lifecycle. Concurrent unpaid demo orders therefore must not be treated as confirmed stock commitments.
- Some model-level financial relationships (for example, reconciliation of ledger entries to real paid purchases) remain inactive because real purchase settlement is not implemented.

### Verification

The new security and data-integrity tests are included in the backend CI suite, which starts PostgreSQL, applies migrations, checks migration/model parity, runs Ruff and pytest. Merge only after the GitHub Actions backend and frontend checks complete successfully.


## Ninth audit pass — responsive UI, accessibility and interaction polish

### Corrections made

1. Added a keyboard-visible **Skip to content** link and a matching main-content landmark.
2. Kept all five primary desktop navigation links visible at tablet widths instead of hiding Community between desktop and mobile breakpoints.
3. Aligned the main layout, cart and outfit-detail mobile breakpoints at 760px so tablet/mobile navigation and page layouts switch consistently.
4. Added visible keyboard focus styling for textareas as well as buttons, links, inputs and selects.
5. Added a reduced-motion media query to reduce transitions and animations when the operating system requests reduced motion.
6. Made toast notifications wrap and stay within the viewport on narrow screens.
7. Product detail galleries now use the image URLs returned by the catalog API; single-image products no longer show nonfunctional previous/next controls.
8. Added accessible names to product gallery navigation, wishlist and quantity controls, and exposed filter expansion state with `aria-expanded`.
9. The Creator payout preview now identifies itself as a modal dialog with an accessible title and close-button name. The payout remains a non-functional demo preview.
10. Community lookbook cards now open the curated Explore lookbook view rather than navigating to a fixed sample outfit ID.

### Review findings retained

- The app has responsive CSS for mobile and tablet layouts, a viewport meta tag, visible focus styles and semantic navigation landmarks.
- The current UI still contains explicitly documented preview controls for creator payouts, creator discovery, community challenges, product reviews/FAQs and some profile metrics.
- Outfit-detail social actions are still local preview interactions; Community feed actions are account-backed.
- Some support/footer links are placeholders and do not lead to implemented support pages.
- CSS and source review is not a substitute for visual testing on actual Chrome, Firefox, Safari and mobile devices. No live browser session or device viewport run was available during this audit.

### Verification

- Frontend CI runs the production build and dependency audit after these changes.
- This pass is a source/CSS accessibility and responsive-layout audit. It does not claim pixel-perfect cross-browser verification or a real-device test.

## Tenth audit pass — deployment and demo readiness

### Findings from deployment review

- The repository-root `docker-compose.yml` intentionally provisions PostgreSQL only. It is a local development database service, not a full production stack.
- Compose uses PostgreSQL 17 Alpine, a named persistent volume, a localhost-only host port, a database-aware readiness check and a required root `.env` password. The Compose validation workflow checks the resolved configuration against `.env.example`.
- The FastAPI service had no container build definition. Added `backend/Dockerfile` using Python 3.12 slim, a dedicated non-root runtime user and the existing app/migration files.
- The API container does not run schema migrations at startup. Deployment instructions use a one-off migration/release command to avoid each replica attempting migrations independently.
- Production settings now normalize the environment name and require explicit non-localhost CORS origins as well as the existing production JWT/database/debug checks. This also ensures docs/OpenAPI are disabled when the environment is supplied with different capitalization.
- Backend CI now builds the Docker image in addition to migrations, model parity, lint and tests.
- Added backend `.dockerignore` to keep local environment files, virtual environments, test caches and test sources out of the container build context.
- Updated root and backend READMEs with the separate frontend/API/database deployment model, required environment variables and migration release step.

### Remaining deployment blockers / operational work

- No frontend Dockerfile or complete all-in-one production Compose stack is provided; deploy the Vite frontend as a static site separately.
- No cloud provider, domain, TLS termination, managed PostgreSQL instance, secret manager, backups, monitoring, log aggregation or alerting has been configured.
- No production deployment has been performed from this repository. CI image-build success verifies the Dockerfile builds, not that a cloud deployment is live.
- The root `.env.example` contains development-only credentials. Replace them for local shared environments and never reuse them in production.
- There is no tracked `package-lock.json`; frontend CI still uses `npm install`, so dependency resolution is not yet fully reproducible.
- No seeded demo catalog is guaranteed by migrations. The hackathon demo needs an explicit, repeatable catalog seed/data-import step before presenting product browsing and styling flows.
- Payment collection, creator payouts, premium entitlement activation, stock reservation and other documented prototype boundaries remain intentionally out of scope.

### Validation

- Compose configuration validation remains enforced by `.github/workflows/compose-check.yml`.
- Backend CI now additionally runs `docker build -t audegency-api:ci .` from the backend directory.
- Backend CI still applies migrations, checks Alembic model parity, runs Ruff and pytest.
- Frontend CI still runs dependency advisory reporting, blocking `npm audit --audit-level=moderate` and the Vite production build.
- This pass validates deployment configuration and image build in CI. It does not claim a live cloud deployment, browser-based full-stack test or production operational readiness.

### Final hackathon readiness status

The project is a functional, CI-checked hackathon prototype with a documented local setup and a buildable backend container. Before the live demo, configure a reachable API/database, run migrations, load representative catalog data, set the frontend API URL and exact CORS origin, and test the complete demo journey in the target hosting environment.