---
name: saas-sidebar-redesign
description: Redesign this Vue 3 app's UI into a modern SaaS-style interface - a vertical navigation sidebar on the left instead of the top nav bar, consistent spacing tokens, and a polished professional look. Use when asked to redesign the layout or navigation, add a sidebar, modernize the UI, or make the app look like a SaaS product. Includes the known pitfalls in this codebase.
---

# SaaS Sidebar Redesign

Goal: replace the top nav (`header.top-nav` in `client/src/App.vue`) with a fixed left sidebar. Apply one spacing and color system across all views. Keep every behavior working.

## Hard rules

- Every `.vue` create or significant edit goes to the **vue-expert** subagent (root `CLAUDE.md`). Give it this file's checklist in the brief.
- No new dependencies. No icon fonts or UI kits, because the repo pins the public npm registry and has no lockfile. Use inline SVG icons.
- No emojis in UI. Palette: slate `#0f172a`, `#64748b`, `#e2e8f0`. Status colors: green, blue, yellow, red.
- Restyle only. Don't change routes, API calls, filter logic or i18n behavior.

## Current layout (read before editing)

| Thing | Where | Note |
|-------|-------|------|
| Top nav | `App.vue` `<header class="top-nav">`, `.nav-container` height `70px`, sticky, `z-index: 100` | Contains logo, 7 `router-link`s, `LanguageSwitcher`, `ProfileMenu` |
| Global styles | `App.vue` `<style>` (**not scoped**) | `.page-header`, `.stats-grid`, `.stat-card`, `.card`, `.card-header`, `.card-title`, `.table-container`, `.badge`, `.loading`, `.error` are used by every view |
| Filter bar | `components/FilterBar.vue`, scoped, `position: sticky; top: 70px; z-index: 90` | `top: 70px` is coupled to the header height |
| Dropdowns | `LanguageSwitcher.vue`, `ProfileMenu.vue`: menus are `position: absolute; top: calc(100% + 0.5rem)` | They open downward |
| Content width | `.main-content` and `.nav-container` use `max-width: 1600px` | |
| Modals | `ProfileDetailsModal`, `TasksModal` in `App.vue` | Must stay above the sidebar |

## Target design

- **Shell:** `.app` becomes a CSS Grid with `grid-template-columns: var(--sidebar-width) 1fr`. The sidebar is `position: sticky; top: 0; height: 100vh`, and the main column scrolls.
- **Sidebar, top to bottom:** brand block (company name and subtitle), nav list (icon + label, active state), spacer, then `LanguageSwitcher` and `ProfileMenu` pinned to the bottom.
- **Main column:** `FilterBar` (sticky at `top: 0`), then `<main class="main-content">`.
- **Tokens:** define these in `:root` in the `App.vue` global style and use them everywhere. Don't use raw px in new CSS.
  ```css
  :root {
    --sidebar-width: 240px;
    --space-1: 0.25rem; --space-2: 0.5rem; --space-3: 0.75rem;
    --space-4: 1rem; --space-6: 1.5rem; --space-8: 2rem;
    --radius-sm: 6px; --radius-md: 10px;
    --color-text: #0f172a; --color-muted: #64748b; --color-border: #e2e8f0;
    --color-bg: #f8fafc; --color-surface: #ffffff; --color-accent: #2563eb;
    --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
    --z-sidebar: 100; --z-filterbar: 90; --z-dropdown: 1000; --z-modal: 2000;
  }
  ```
- **Polish:** one card style (surface, 1px border, `--radius-md`, `--shadow-sm`, `--space-6` padding). Use the same header spacing on every page. Use `font-variant-numeric: tabular-nums` on numbers and table money columns. Add a visible `:focus-visible` ring.
- **Responsive:** below `1024px`, collapse the sidebar to a hamburger-toggled drawer that overlays the content. Close it on route change.

## Steps

1. Read `App.vue` and the three components listed above. Capture before screenshots of `/`, `/orders` and `/restocking` with Playwright.
2. Brief vue-expert with the target design and this checklist. Edit `App.vue` first, then `FilterBar.vue`, `LanguageSwitcher.vue` and `ProfileMenu.vue`. Views should only need token swaps.
3. Build with `cd client && npm run build`. It must pass.
4. Verify in the browser (see Verification), then run the **code-reviewer** subagent on the diff.

## Pitfalls checklist (each one has bitten this repo)

1. **Sticky offset coupling.** `FilterBar` uses `top: 70px` because of the old header. With the header gone, set it to `top: 0`, otherwise a 70px gap appears or the bar overlaps content.
2. **Dropdowns opening off-screen.** In the bottom of the sidebar, menus that open downward get clipped. Open them upward (`bottom: calc(100% + var(--space-2)); top: auto`), and check they aren't clipped by the sidebar's `overflow`. Use `overflow-y: auto` only on the nav list, not on the whole sidebar.
3. **Global vs scoped CSS.** `App.vue` styles are global and shared by every view. Don't rename or delete `.card`, `.stat-card`, `.page-header` and similar classes. Restyle them in place. A rename silently unstyles 8 views.
4. **Active nav state.** Links use `:class="{ active: $route.path === '/x' }"`. Keep an exact match for `/`, otherwise Overview stays highlighted everywhere. Drive the links from one `navItems` array with `path`, `labelKey` and `icon`, and use `item.path` as the `:key`, never the index.
5. **Hardcoded label.** The Reports link text is the literal `Reports`, not `t(...)`. While moving it, add `nav.reports` to **both** `locales/en.js` and `locales/ja.js`. Every new UI string needs a key in both files.
6. **Japanese labels are longer.** Test the sidebar with the language switched to Japanese. Labels must truncate with `text-overflow: ellipsis`, not wrap or overflow.
7. **Composables at setup top level.** Call `useI18n()` and `useFilters()` once at the top of `setup()`, and destructure what you need, such as `t`, `currentLocale` and `currentCurrency`. Never call them inside click or async handlers.
8. **Currency formatting.** `formatCurrency` in `utils/currency.js` rounds to 0 decimals, so $12.50 shows as "$13". Use `formatCurrencyWithDecimals(v, currency, 2)` for unit prices and line totals. Don't "simplify" those call sites back to `formatCurrency` during restyling.
9. **Z-index order.** Use the order modal > dropdown > sidebar > filter bar, with the tokens. Check that the Profile and Tasks modals cover the sidebar.
10. **Width math.** Remove `max-width: 1600px` centering from `.nav-container`. Keep it on `.main-content` inside the main column, otherwise wide screens show a gap between the sidebar and the content.
11. **Keys and dates.** Any new `v-for` uses a stable key. Validate dates (`!isNaN(d.getTime())`) before formatting.

## Verification

- **Servers:** use `/start`. If the backend was already running from before a server-side change, restart it (kill `:8001`). A stale process returns 404 for new endpoints and looks like a frontend bug.
- **Playwright snapshots of these pages are very large** (over 150K chars). Prefer `browser_evaluate` that returns targeted `innerText`, `getBoundingClientRect()` values or computed styles. Save screenshots with `browser_take_screenshot` instead of reading full snapshots.
- **Range sliders:** set them through `browser_evaluate` by setting `value`, then dispatching `input` and `change` events. Clicking doesn't move them.
- Check at 1440x900 and 800x900 (`browser_resize`):
  - [ ] The sidebar is visible, and the active item matches the route for all 7 routes. `/` is active only on the Overview page.
  - [ ] FilterBar sticks to the top of the main column with no gap. Filters still change data.
  - [ ] The language and profile dropdowns open fully visible, and the Profile/Tasks modals sit above the sidebar.
  - [ ] Japanese labels fit. Currency switches to JPY.
  - [ ] At 800px, the drawer opens and closes and closes on navigation.
  - [ ] No new console errors. The existing `tasks` 404 is pre-existing and unrelated.
  - [ ] `npm run build` passes.

## Done when

All checklist items pass, the code-reviewer finds no real issues, and before/after screenshots are shown to the user.
