# Third-party UI code and libraries

Third-party design code and libraries used by the web app (`frontend/`).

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

## lucide-react 1.73.0 (npm dependency, icons)

| | |
| --- | --- |
| Publisher | Lucide contributors (https://lucide.dev) |
| Licence | ISC (Lucide); some icons derive from Feather (MIT) |
| Our use | One icon set across the app (navigation, buttons, outcome icons next to their text labels). Installed from npm, not copied |

## Uiverse components and supplied references

The shared primary button's icon motion adapts [Smart Moth by Adam Giebl](https://uiverse.io/adamgiebl/smart-moth-68), an MIT-licensed Uiverse element. The app keeps its existing buttons, links, accessible labels, and disabled states. The Uiverse notice is retained in `frontend/src/vendor/uiverse/LICENSE`.

The home page uses the supplied Nudge reference for its centered editorial layout and soft palette. The wide original laboratory illustration and project content follow the editorial layout of the supplied captures. The screening workspace adapts the original interactive canvas sculpture from the supplied MIT Ink Orbit template by Kedhareswer Naidu. Its source and license are in frontend/src/vendor/ink-orbit. The screening progress button adapts the [Bloom equalizer by Uiverse Astronaut](https://uiverse.io/uiverse-astronaut/helpless-mayfly-64).
