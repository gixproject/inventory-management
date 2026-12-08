---
name: verify-ui
description: Verify UI or design changes in this Vue app with the Playwright MCP - screenshots, every nav route loads, active state, layout checks, console errors. Use after any .vue, CSS, layout, or styling change, or when asked to test/verify the UI in the browser.
---

# Verify UI changes (Playwright MCP)

Fast, low-context check that a design change works. Report pass/fail per item; do not fix code unless asked.

## 1. Servers
- `curl -s -o /dev/null -w "%{http_code}" http://localhost:3000` and `:8001/`. Both 200 = running. Otherwise use `/start`.
- Backend changed since it started? Kill `:8001` and restart. A stale process returns 404 for new endpoints.

## 2. Rules that save time
- Snapshots of these pages exceed 150K chars. Use `browser_evaluate` that returns small JSON or `innerText`, never rely on reading full snapshots.
- Screenshots save to `.playwright-mcp/` (gitignored), whatever `filename` says. Never commit that folder.
- Sidebar collapsed state persists in `localStorage.sidebarCollapsed`. Clear it first for a known start: `localStorage.removeItem('sidebarCollapsed'); location.reload()`.
- Range sliders: set `value`, then dispatch `input` and `change` events. Clicks do not move them.
- Ignore pre-existing noise: tasks 404 (`Failed to load tasks`) and `Failed to resolve component: PurchaseOrderModal`.

## 3. Checks
Run at 1440x900, then 800x900 (`browser_resize`).

1. **Screenshot** `/` with `browser_take_screenshot`. Show it to the user.
2. **All routes load.** One evaluate call:
   ```js
   async () => {
     const hrefs = [...new Set([...document.querySelectorAll('aside nav a')].map(a => a.getAttribute('href')))];
     const out = [];
     for (const href of hrefs) {
       document.querySelector(`a[href="${href}"]`).click();
       await new Promise(r => setTimeout(r, 2000));
       out.push({ href, path: location.pathname,
         h2: document.querySelector('main h2')?.innerText,
         active: document.querySelector('aside a.active')?.getAttribute('href'),
         error: document.querySelector('main .error')?.innerText || null,
         loading: !!document.querySelector('main .loading') });
     }
     return out;
   }
   ```
   Pass: `path === href`, `active === href` (`/` active only on Overview), `h2` set, `error` null, `loading` false.
3. **Layout.** Evaluate `getBoundingClientRect()` for `aside` (240px expanded, 64px collapsed), the filter bar (`top` 0 when scrolled), and `document.documentElement.scrollWidth <= innerWidth` (no horizontal scroll).
4. **Dropdowns and modals.** Click the language and profile buttons. The menu rect must sit fully inside the viewport. Open the Profile/Tasks modal and check `elementFromPoint` over the sidebar returns the modal overlay.
5. **Japanese.** Switch language to Japanese. Nav labels must not wrap (`scrollHeight` equals one line). Currency shows JPY.
6. **Console.** `browser_console_messages`: no new errors beyond the known noise.
7. **Build.** `cd client && npm run build` passes.

## 4. Report
A table: check, result, evidence (number or message). List anything not verified and why.
