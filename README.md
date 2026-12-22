# AUDEGENCY — Fashion discovery & styling

Responsive React + Vite frontend for the AUDEGENCY hackathon project.

## Included pages

- **Home** — seasonal hero, shopping benefits, shop-by-occasion, Mix & Match and Size & Fit promotional sections, and trending product cards.
- **Explore** — category browsing, product filters, occasion and size selections, price range, sorting, grid/list view, curated lookbooks, and a mobile filter drawer.

## Tech

- React 18
- Vite
- React Router
- Lucide React
- Plain CSS with responsive breakpoints

## Run locally

```bash
npm install
npm run dev
```

Create a production build with:

```bash
npm run build
npm run preview
```

## Project structure

```text
src/
  components.jsx   # Shared header, logo, navigation, cards, promo sections
  data.js          # Demo product, occasion and lookbook data
  pages.jsx        # Home and Explore page components
  App.jsx          # Shared app state and route wiring
  main.jsx         # Vite entry point
  styles.css       # Design tokens, desktop and mobile layouts
```

## Notes

- Product and lookbook entries are frontend demonstration data. Replace `src/data.js` with API-backed data when the backend/catalog is ready.
- Wishlist and bag interactions currently use in-memory frontend state; they are not persisted or connected to checkout.
- The Outfit Builder, Fit Advisor, Premium, Profile and Lookbook navigation entry points are placeholders for subsequent feature implementation. The pricing distinction for free preset looks and premium community-created looks is reflected in the Home page messaging.
- Product imagery is loaded from Unsplash URLs. Replace with approved project assets before production.
