# AUDEGENCY — Fashion discovery & styling

Responsive React + Vite frontend for the AUDEGENCY hackathon project.

## Pages

- **Home** — campaign hero, benefits, shop by occasion, outfit builder and fit advisor promotions, trending products.
- **Explore** — searchable catalog, category/occasion/price/size filters, sorting, grid/list view and curated lookbooks.
- **Style Studio** — outfit composition, editable pieces, price total, free preset looks, saved drafts and a publish-preview state.
- **Smart Fit** — preference-led fit/style form and demo catalog recommendations.
- **Community** — creator feed, categories/tags, demo follow/like/save interactions, challenges and lookbooks.
- **Profile** — style overview, stats, outfits, saved collections, wishlist and achievements.

## Run frontend locally

```bash
npm install
npm run dev
```

Build with `npm run build`.

## Frontend stack

React 18, Vite, React Router, Lucide React and responsive CSS.

## Code map

```text
src/
  components.jsx   # Shared brand, header, mobile nav, footer, cards and promos
  data.js          # Demo product, occasion and lookbook data
  pages.jsx        # Home and Explore
  newPages.jsx     # Style Studio, Smart Fit, Community and Profile
  App.jsx          # Shared app state and routes
  main.jsx         # Vite entry
  styles.css       # Core design system
  new-pages.css    # Additional page layouts and responsive styles
PROJECT_DECISIONS.md
```

See [PROJECT_DECISIONS.md](./PROJECT_DECISIONS.md) for feature and monetization decisions.

## Integration notes

Community, profile, AI/fit and publishing interactions are currently frontend demos. Authentication, catalog APIs, persistent wishlist/bag, AI inference, creator payments, post uploads, comments and community data need backend integration. Demo product imagery currently uses Unsplash.

## Backend (FastAPI + PostgreSQL)

The backend foundation lives in [`backend/`](./backend/). It includes an async FastAPI application, PostgreSQL/SQLAlchemy session setup, Alembic migration configuration, health endpoints and tests.

See [`backend/README.md`](./backend/README.md) for local setup, database startup, API documentation and quality checks. The frontend remains runnable independently with `npm install` and `npm run dev`.
