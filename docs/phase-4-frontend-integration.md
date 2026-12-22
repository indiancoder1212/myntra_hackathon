# Phase 4 — Frontend/API integration

## Connected flows in this slice

- API client configured by `VITE_API_BASE_URL` (defaults to `http://localhost:8000/api/v1`).
- Registration, login, access-token refresh, logout and current-user session restoration.
- Catalog category/product fetch and mapping into the existing product-card view model. The existing sample catalog remains available when the backend is offline or has no seeded products.
- Signed-in cart and wishlist loading, add/remove operations, and cart quantity updates.
- Signed-in checkout creates a backend address and order; the UI clearly displays that the payment intent is pending and no payment has been collected.
- Guest cart and guest checkout remain local preview functionality and are not presented as real orders.
- Header account shortcut routes to Profile for signed-in users and Sign in otherwise.

## Local configuration

Create a root `.env` from `.env.example` and set `VITE_API_BASE_URL` if the API is not running at `http://localhost:8000/api/v1`.

Run the API and frontend separately. The backend must have its PostgreSQL database migrated and catalog records seeded before the live catalog can show products.

## Current integration boundaries

- The product API uses backend slugs/UUIDs and variant IDs. Cart requests are sent only when a signed-in catalog product has a backend variant.
- Backend checkout currently creates a pending payment intent. It does not collect payment, confirm an order as paid, support COD fulfilment, or activate a subscription.
- Outfit builder publishing, community interactions, creator dashboards, profile editing, Smart Fit saving and AI stylist generation still contain preview/local-only behavior and are follow-up integration tasks.
- Creator/outfit attribution is not yet persisted in cart items by the current backend cart schema.
- Automated end-to-end browser tests and a real PostgreSQL-backed frontend checkout test remain required.

## Validation

Run `npm ci` then `npm run build` from the repository root. Run backend checks from `backend` with `ruff check app tests` and `pytest`. Validate the API against a migrated database with seeded categories, products, variants and inventory before demoing checkout.
