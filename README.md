# AUDEGENCY — Fashion discovery & styling

Responsive React + Vite frontend for the AUDEGENCY hackathon project.

## Pages

- **Home** — campaign hero, benefits, shop by occasion, outfit builder and fit advisor promotions, trending products.
- **Explore** — searchable catalog, category/occasion/price/size filters, sorting, grid/list view and curated lookbooks.
- **Style Studio** — outfit composition, editable pieces, price total, free preset looks, saved drafts and a publish-preview state.
- **Smart Fit** — preference-led fit/style form and demo catalog recommendations.
- **Community** — creator feed, categories/tags, demo follow/like/save interactions, challenges and lookbooks.
- **Profile** — style overview, stats, outfits, saved collections, wishlist and achievements.

## Run locally

```bash
npm install
npm run dev
```

Build with `npm run build`.

## Stack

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

See [PROJECT_DECISIONS.md](./PROJECT_DECISIONS.md) for feature and monetization decisions captured for the project.

## Integration notes

All newly added community, profile, AI/fit and publishing interactions are frontend demos. Authentication, catalog API, persistent wishlist/bag, AI inference, creator payments, post uploads, comments and community data need backend integration. Demo product imagery is loaded from Unsplash and should be replaced with approved project assets before production.
