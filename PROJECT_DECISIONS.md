# AUDEGENCY — Product decisions & frontend reference notes

This file records the product and experience decisions shared in the hackathon project conversations so future frontend work stays consistent.

## Product concept

AUDEGENCY is a fashion discovery and styling platform. The experience should combine shopping, outfit creation, fit confidence and a fashion community rather than behave like a basic product listing website.

## Pages and main responsibilities

- **Home:** seasonal campaign hero, category/occasion discovery, shopping benefits, Trending Looks, Mix & Match entry point and Smart Fit entry point.
- **Explore:** searchable catalog with category, occasion, budget, size availability and related filters; sorting and responsive grid/list layouts.
- **Style Studio:** combine tops, bottoms, footwear and accessories into a complete outfit; show outfit pieces and combined price; save drafts and share/publish a look.
- **Smart Fit / AI Advisor:** collect practical shopping preferences and provide fit/style guidance. The current frontend is a demo; live AI and brand size-chart data are not connected.
- **Community:** discover outfits, lookbooks, style tips and challenges; support creator discovery and social interactions.
- **Profile:** personal style overview, created outfits, saved items, wishlist, lookbooks, achievements and activity.

## Mix & Match monetization decision

- Some predefined outfits/lookbooks should be free to access.
- Community-created/user-created outfits are a Premium-access feature.
- Creators whose outfits become popular/featured can receive a share from the company, subject to the eventual creator/revenue-share policy.
- Keep this distinction visible in the UI. Do not present every outfit as automatically free.

## Reusable frontend system

Use shared components and tokens for the brand logo, desktop header, mobile navigation, footer, buttons, section headings, product cards, promo panels, badges, and page containers. Home, Explore and new pages should retain the same pink/cream/black AUDEGENCY visual identity and responsive behavior.

## Current implementation status

- Home and Explore are implemented with sample catalog data and frontend-only interactions.
- Style Studio has a local draft flow and outfit price preview; publishing/sharing is UI-only until auth, backend storage and community APIs exist.
- Community likes/follows/saves are local page state; post creation, comments and creator rewards require backend/account services.
- Profile values and social metrics are sample/demo content; profile persistence and account services are not connected.
- Smart Fit uses a demo catalog matching flow; no live AI inference or brand-specific size recommendation guarantee is implemented.
- Product catalog, wishlist, bag and search are not yet connected to a production backend.

## Reference image note

The uploaded `ai.webp` and `style_studio.webp` references show the same Style Studio screen. No separate AI screen image was provided. The dedicated Smart Fit / AI Advisor page is therefore based on the previously agreed Smart Size & Fit Advisor feature and should be refined when a distinct AI-page reference is supplied.
