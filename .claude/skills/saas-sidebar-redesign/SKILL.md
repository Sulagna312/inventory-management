---
name: saas-sidebar-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface - replace a top navigation bar with a vertical left sidebar, apply a consistent spacing/type/color token system, and polish cards, tables, forms and buttons. Use when the user asks to modernize, restyle or "make professional" a Vue 3 app's layout, or to move navigation into a sidebar.
---

# SaaS Sidebar Redesign for Vue 3

Turn an existing Vue 3 app into a clean SaaS-style interface: fixed left sidebar, a slim top bar for context and actions, and a scrollable content area, all driven by one set of design tokens. This is a visual and layout change. It must not change routes, data loading, API calls, filters or business logic.

## Workflow

Work through these phases in order. Finish and verify each before starting the next.

### 1. Audit (read only)

Before editing anything, find and note:

- **App shell:** the root component (usually `src/App.vue`) and where the current top nav, header and `<router-view>` live.
- **Navigation items:** every `router-link` / route in the router (`src/main.js` or `src/router/*`). Record the path, label, and how labels are produced (hardcoded or i18n keys such as `t('nav.orders')`).
- **Header extras:** anything in the current nav bar besides links (logo, filter bar, language switcher, profile menu, notifications). Each needs a new home.
- **Styling approach:** global CSS in `App.vue`, `style.css`, Tailwind, a UI library, or scoped styles. Reuse it; do not introduce a CSS framework or UI library unless the user asks.
- **Existing tokens:** CSS variables, colors and fonts already in use, plus any design rules in `CLAUDE.md` (for example "no emojis", required palettes). Project rules override this skill.
- **Views:** list `src/views/*.vue` and the repeated patterns in them (cards, stat tiles, tables, badges, modals, buttons).

Summarize the audit for the user in a few lines and state the plan before writing code. If the project's `CLAUDE.md` says .vue changes must go to a specific subagent (such as `vue-expert`), delegate the edits in phases 3-5 to it, passing along this skill's rules.

### 2. Design tokens

Define tokens once as CSS custom properties in the global stylesheet (where the app's global styles already live). Adapt the values to any palette the project mandates; the defaults below are a neutral slate theme.

```css
:root {
  /* Layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 72px;
  --topbar-height: 60px;
  --content-max-width: 1440px;

  /* Spacing: 4px scale. Use only these values for padding, margin and gap. */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-5: 20px; --space-6: 24px; --space-8: 32px; --space-10: 40px;

  /* Radius and elevation */
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Color */
  --color-bg: #f8fafc;          /* app background */
  --color-surface: #ffffff;     /* cards, top bar */
  --color-sidebar: #0f172a;     /* sidebar background */
  --color-sidebar-text: #cbd5e1;
  --color-sidebar-active: #1e293b;
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;
  --color-success: #16a34a; --color-warning: #d97706; --color-danger: #dc2626;

  /* Type */
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --text-xs: 12px; --text-sm: 13px; --text-base: 14px; --text-lg: 16px; --text-xl: 20px; --text-2xl: 24px;
}
```

Rules:
- After this phase, new and edited styles use tokens, not raw hex values or arbitrary pixel spacing.
- Keep status colors (success/warning/danger) consistent with any existing badge colors the app uses.
- Only load a web font if the project already allows external resources; otherwise rely on the system stack.

### 3. App shell and sidebar

Restructure the root component into this layout:

```
+-----------+--------------------------------------+
|  Logo     |  Top bar: page title | filters | user |
|           +--------------------------------------+
|  Nav      |                                      |
|  items    |  <router-view />  (scrolls)          |
|           |                                      |
|  ...      |                                      |
|  footer   |                                      |
+-----------+--------------------------------------+
```

Implementation guidance:

- Use CSS Grid on the shell: `grid-template-columns: var(--sidebar-width) 1fr; min-height: 100vh;`. The sidebar is `position: sticky; top: 0; height: 100vh;` and the main column scrolls.
- **Sidebar contents:** logo/app name at the top, then the nav list, then an optional footer area (language switcher, collapse toggle, version).
- **Nav items:** keep the same `router-link` targets and the same label source (keep i18n keys if used). Each item is a full-width row: `padding: var(--space-2) var(--space-3); border-radius: var(--radius-md); gap: var(--space-3)`. Use `router-link-active` / `router-link-exact-active` (exact for `/`) instead of hand-written `$route.path` comparisons where possible.
- **Active state:** background `--color-sidebar-active`, white text, and a 3px left indicator bar in `--color-primary`. Hover: slightly lighter background. Visible `:focus-visible` outline.
- **Icons:** optional. If added, use simple inline SVG icons (16-20px, `stroke="currentColor"`) defined in a small `NavIcon` component or inline. Never emojis. Do not add an icon library dependency unless the user agrees.
- Group items under small uppercase section labels (for example "Overview", "Operations", "Finance") only when there are more than about 6 items.
- **Top bar:** height `--topbar-height`, `--color-surface` background, bottom border. Left: current page title (derive from route meta or the nav label map). Right: global controls moved from the old nav (filters, profile menu, notifications). If the app has a global filter bar that is too wide for the top bar, place it as a sticky row directly beneath the top bar instead.
- **Content area:** `padding: var(--space-8)`, inner wrapper `max-width: var(--content-max-width)`.
- Accessibility: sidebar is a `<nav aria-label="Main">`, the active link gets `aria-current="page"` (router-link does this automatically), and keyboard tab order is sidebar then top bar then content.

### 4. Responsive behavior

- **>= 1024px:** full sidebar.
- **768-1023px:** collapsed sidebar (`--sidebar-width-collapsed`) showing icons only, labels in `title` attributes/tooltips. If no icons exist, keep the full sidebar down to 768px instead.
- **< 768px:** sidebar becomes an off-canvas drawer opened by a menu button in the top bar, with a backdrop; close it on route change and on Escape.
- Persist the collapsed/expanded choice in `localStorage` (wrapped in try/catch).
- Keep sidebar open/collapsed state in a small composable (for example `useSidebar.js`) rather than in deeply nested components.

### 5. Polish views consistently

Apply the same treatment to every view, without changing what data it shows:

- **Page header:** title (`--text-2xl`, weight 600) with optional muted subtitle and right-aligned actions. Remove duplicate titles if the top bar already shows the page name; keep one.
- **Cards:** `--color-surface`, 1px `--color-border`, `--radius-lg`, `--shadow-sm`, padding `--space-6`. Card header: title `--text-lg` weight 600, `--space-4` below.
- **Stat tiles / KPIs:** muted uppercase label (`--text-xs`, letter-spacing 0.04em), value `--text-2xl` weight 600, optional delta in success/danger color. Lay out with `display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--space-6)`.
- **Tables:** header row with `--color-bg` background, `--text-xs` uppercase muted labels; rows `--space-3` vertical padding, 1px bottom border, hover background; numbers right-aligned with `font-variant-numeric: tabular-nums`. Wrap wide tables in an `overflow-x: auto` container.
- **Badges/status pills:** `--radius-sm`, `--text-xs`, weight 500, soft tinted background with matching darker text.
- **Buttons:** one primary style (solid `--color-primary`), one secondary (surface + border), one ghost. Height 36px, `--radius-md`, visible focus ring, disabled state at 50% opacity with `cursor: not-allowed`.
- **Forms/inputs/selects/sliders:** height 36px, 1px border, `--radius-md`, focus ring in `--color-primary`.
- **Modals:** `--radius-lg`, `--shadow-md`, `--space-6` padding, backdrop `rgba(15, 23, 42, 0.4)`.
- **Spacing between sections:** `--space-8`. Between items within a section: `--space-4` to `--space-6`. Do not mix in one-off values.
- Loading, empty and error states keep working and are styled as muted centered text inside the card.

Prefer shared global utility classes (`.card`, `.page-header`, `.btn`, `.badge`, `.table`) in the global stylesheet over copy-pasting the same scoped CSS into every view. Remove styles that become dead after the old top nav is gone.

### 6. Verify

- Run the build (`npm run build` or the project's equivalent) and fix any errors.
- Run existing frontend tests if present.
- Visit every route at desktop (1440px), tablet (900px) and mobile (390px) widths, using a browser automation tool if available (for example Playwright MCP). Check: active nav state matches the route, no horizontal page scroll, filters and menus still work, modals still open, charts still render and resize.
- Confirm no functional changes: same routes, same API calls, same filter behavior.
- Report to the user: files changed, new shared classes/composables, anything not verified, and screenshots if a browser tool was available.

## Guardrails

- Do not change routes, API clients, data models, store/composable logic or filter semantics.
- Do not add dependencies (UI kits, icon packs, CSS frameworks) without asking.
- Follow project rules in `CLAUDE.md` (palette, no emojis, required subagents, v-for keys, Composition API style).
- Keep i18n working: any new visible text gets keys in every locale file.
- Make changes in small, reviewable steps (tokens, shell, responsive, views) so each can be checked.
