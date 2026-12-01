# Third-party UI code and libraries (landing page)

Third-party design code and libraries used by the landing page (`frontend/src/landing/`, `frontend/src/vendor/cairn/`).

## Cairn Agents Landing (vendored, modified)

| | |
| --- | --- |
| What | Landing-page component: the "window" hero that opens on scroll, masked headline rise, drawn ridgeline art, count-up statistics, call-to-action window, nav that folds into a sheet under 860 px, reduced-motion handling |
| Author | Kedhareswer Naidu (https://kedhar.pages.dev) |
| Source | https://kedhar-components.pages.dev/#cairn-agents-landing |
| Licence | MIT. Full text in `frontend/src/vendor/cairn/LICENSE`; the notice and author credit are at the top of every vendored file |
| Where | `frontend/src/vendor/cairn/Cairn.tsx`, `motion.ts`, `cairn.css` |
| Changes | Trimmed to the ember palette and light scheme. Colours, type, spacing and radii are mapped onto `src/theme.ts` tokens. Removed: Unsplash photos (only the drawn ridgelines are used, so the page works offline), voice-agent canvas, call transcript, speech synthesis, logo marquee, testimonials, contact dialog. The pill button is now a React Router link, and its rolling duplicate label is `aria-hidden` so the accessible name is not read twice. The menu sheet closes on Esc and gives focus back to the menu button. Text contrast was raised to WCAG 2.1 AA |

The page footer also credits Cairn: "Landing design adapted from 'Cairn Agents Landing' by Kedhareswer Naidu (MIT licence)."

## GSAP 3.15.1 (npm dependency `gsap`, includes ScrollTrigger)

| | |
| --- | --- |
| Publisher | GreenSock / Webflow (https://gsap.com) |
| Licence | **GSAP Standard "No Charge" License** (https://gsap.com/standard-license), as stated in the package's `package.json`. It is **not** an open-source (OSI) licence: Webflow owns GSAP, and you get a free licence to use it |
| Allowed | Use at no charge, commercial use included, on any website, web application or digital interface |
| Not allowed | Using GSAP in tools that let users build visual animations without code, or to help build a product that competes with Webflow's visual animation building features. Also not allowed: reverse engineering GSAP to build competing products, or removing or altering its proprietary notices. Webflow can end the licence if its terms are broken |
| Our use | Scroll and intro animations on a university research prototype, which is a permitted use. GSAP is installed from npm and is not copied into the repository |

## uiverse.io components

None used. Buttons, cards, badges and toggles on the landing page come from the vendored Cairn code above or were written for this project.

## Inspiration only

https://getnudge.info/ was looked at only for layout rhythm and polish. No text, images, logos, illustrations or code were copied from it.
