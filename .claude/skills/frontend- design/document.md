# Spendly Design System

Extracted from `static/css/style.css`. Treat this as the source of truth — if the live file has diverged, prefer the live file and update this doc.

## Color tokens

```css
--ink: #0f0f0f;          /* primary text */
--ink-soft: #2d2d2d;     /* secondary text, form labels */
--ink-muted: #6b6b6b;    /* tertiary text, subtitles */
--ink-faint: #a0a0a0;    /* placeholders, faint deltas */

--paper: #f7f6f3;        /* page background */
--paper-warm: #f0ede6;   /* section backgrounds (features, mock cards) */
--paper-card: #ffffff;   /* card surfaces */

--accent: #1a472a;       /* forest green — primary action, positive state */
--accent-light: #e8f0eb; /* accent tint background (badges) */
--accent-2: #c17f24;     /* warm amber — secondary highlight */
--accent-2-light: #fdf3e3;

--danger: #c0392b;       /* errors, negative deltas */
--danger-light: #fdecea;

--border: #e4e1da;       /* standard hairline border */
--border-soft: #eeebe4;  /* lighter divider, e.g. progress track background */
```

## Typography

```css
--font-display: 'DM Serif Display', Georgia, serif;  /* headings, hero, titles */
--font-body: 'DM Sans', system-ui, sans-serif;         /* everything else, including nav-brand/UI labels */
```

Loaded via Google Fonts in `base.html`:
`DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600`

Only weights 300/400/500/600 of DM Sans are loaded — don't reference 700+ unless you add the weight to the font link.

Usage pattern: display font for section/page titles (`.hero-title` currently uses `--font-body` at weight 700 for a punchier look, `.feature-title`/`.cta-title`/`.auth-title`/`.legal-title` use `--font-display`). When in doubt for a new page title, prefer `--font-display` — it's the more common pattern.

## Spacing & shape scale

```css
--max-width: 1200px;   /* page content max-width */
--auth-width: 440px;   /* narrow single-column layouts (auth, maybe settings) */

--radius-sm: 6px;   /* buttons, inputs */
--radius-md: 12px;  /* cards */
--radius-lg: 20px;  /* large feature panels, modals */
```

Padding conventions observed: cards use `1.25rem`–`2rem` padding; form inputs use `0.6rem 0.875rem`; buttons use `0.65rem 1.5rem` (inline) or `0.7rem` full-width (`.btn-submit`).

## Breakpoints

```css
@media (max-width: 900px) { /* tablet: collapse multi-column grids to 1 column */ }
@media (max-width: 600px) { /* mobile: hide secondary nav links, tighten section padding */ }
```

## Reusable class catalog

### Layout / chrome
- `.navbar` / `.nav-inner` / `.nav-brand` / `.brand-icon` / `.nav-links` / `.nav-cta` — sticky top nav, already in `base.html`, don't redefine per-page
- `.main-content` — wraps `{% block content %}`
- `.footer` / `.footer-inner` — already in `base.html`

### Buttons
- `.btn-primary` — solid ink background, switches to accent on hover. Main CTA.
- `.btn-ghost` — outlined, inverts to solid ink on hover. Secondary CTA.
- `.btn-submit` — full-width solid button for form submission (auth forms use this).

### Cards
- `.feature-card` — white card, border, `radius-md`, `2rem` padding. Good generic content-card base.
- `.auth-card` — same idea, used for the login/register form container.
- `.mock-stat` — small stat card: label (`.mock-stat-label`), big value (`.mock-stat-value`), delta (`.mock-stat-delta`, with `-red`/`-green` modifiers). **This is the closest existing pattern to a dashboard stat/KPI card** — reuse this pattern (renamed appropriately) for any new stats/summary UI.
- `.mock-bars` / `.mock-bar-row` / `.mock-bar-track` / `.mock-bar` — horizontal bar-per-category pattern (with `-food`/`-travel`/`-bills` color modifiers). **Reuse this for any category-breakdown UI** (e.g. spending by category).

### Forms
- `.form-group` — label + input wrapper, `1.25rem` bottom margin
- `.form-input` — text input style, focus ring via `border-color: var(--accent)`
- `.auth-error` — inline validation/error banner (danger-tinted)

### Badges / pills
- `.hero-badge` — pill badge with dot, accent-tinted background. Reuse for any "status pill" need (e.g. category tag, budget status).

### Modal
- `.modal-overlay` / `.modal-content` / `.modal-close` / `.modal-video-wrap` — full-screen dim overlay with centered card and circular close button. Currently used for a video modal; the shell is generic enough to reuse for any modal (e.g. "add expense" quick-add).

### Sections
- `.hero` / `.hero-inner` — centered, max 700px, for page intros
- `.features` / `.features-inner` — 3-column grid section with warm background
- `.cta-section` / `.cta-inner` — centered closing CTA
- `.legal-section` / `.legal-inner` / `.legal-body` — narrow (720px) prose layout, useful for any long-form text page

## What's NOT there yet (you may need to add, following the same conventions)

- No authenticated-app shell (sidebar/topbar for logged-in pages like dashboard/expenses) — if asked to build one, design it using the same tokens (paper background, card surfaces, ink text, accent for active/primary states) and add it as new, clearly commented CSS rather than importing a dashboard template pattern from elsewhere.
- No data-table styles — if a table is needed (e.g. expense list), base it on the card + border + `--border-soft` divider look already used elsewhere, not a generic bordered HTML table.
- No toast/alert component beyond `.auth-error` — extend that pattern (background/color/border trio keyed to a semantic color) rather than inventing a new visual language.