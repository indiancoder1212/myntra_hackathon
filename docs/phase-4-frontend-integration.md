# Phase 4 — Frontend/API integration

## Connected flows

- API client configured by `VITE_API_BASE_URL` (defaults to `http://localhost:8000/api/v1`).
- Registration, login, access-token refresh, logout and current-user session restoration.
- Live catalog categories/products mapped into existing product cards, with a preview catalog fallback when the API is unavailable or unseeded.
- Signed-in cart and wishlist loading, add/remove operations, and cart quantity updates.
- Signed-in checkout creates a backend address and order. Payment remains pending; no money is collected.
- Style Studio saves drafts and publishes outfits through the API, then creates a community post. Guest drafts remain device-local.
- Community loads the authenticated feed and supports text post creation, likes and comments. Media upload and comment retrieval are not implemented.
- Creator Studio loads the creator dashboard, ledger balance and owned outfits; users without a creator profile can submit an application. Payout execution is not implemented.
- Profile loads and updates account display name, shows account orders and saved outfits, and supports logout. Address management and full profile preferences are not yet exposed in the UI.
- Smart Fit stores optional preferences and measurements against an account and requests the backend's baseline size-match recommendations. This is not an ML prediction or a guaranteed fit.
- AI Stylist queries the live catalog using the selected occasion and brief, then renders matching products. It is catalog matching, not generative AI: an AI model/provider and its server-side configuration have not been added.

## Local configuration

Create a root `.env` from `.env.example` and set `VITE_API_BASE_URL` if the API is not running at `http://localhost:8000/api/v1`.

Run the API and frontend separately. PostgreSQL must be migrated and seeded with categories, products, variants and inventory before the live shopping flows can be demonstrated.

## Boundaries and safety

- The product API uses backend slugs/UUIDs and variant IDs. Cart requests are sent only when a signed-in catalog product has a backend variant.
- Backend checkout creates a pending payment intent only. Razorpay collection, verified webhooks, paid-order confirmation, refunds and subscription activation are not active.
- Creator earnings are ledger data only. Payout execution and verified payout-account setup are not implemented.
- Community publishing currently accepts text captions; media upload, comment listing/counts and follow relationships need backend/API work.
- Creator outfit management currently reads owned outfits; archive/delete mutations and analytics events need endpoints.
- Smart Fit measurements are optional and sent only when the user chooses to save them. The recommendation endpoint uses a transparent usual-size match, not an AI fit prediction.
- AI Stylist is connected to catalog search only. Do not describe it as live generative AI until a provider is selected, configured server-side, and tested.
- Creator/outfit attribution is not yet persisted in cart items by the current backend cart schema.
- Automated browser end-to-end tests and real PostgreSQL-backed flow tests remain required.

## Validation

Run `npm ci` then `npm run build` from the repository root. Run backend checks from `backend` with `ruff check app tests` and `pytest`. Validate authenticated flows against a migrated, seeded PostgreSQL database before the demo.
