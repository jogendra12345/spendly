---
name: spendly-frontend
description: Generate production-ready UI pages and components for Spendly, a Flask/Jinja2 personal expense tracker. Produces clean, responsive HTML templates and CSS that match Spendly's existing warm-editorial design system (DM Serif Display + DM Sans, paper/ink palette, forest-green accent, card-based layout). Use this skill whenever the user asks to create UI for, design UI for, rebuild UI for, build a page or component for, or restyle any part of Spendly — even without exact wording, e.g. "make the dashboard page", "I need an expenses table view", "redo the profile page", "add a settings screen".
---

# Spendly Frontend Design

## What this skill does

Given a page or component name (plus optional constraints, data shape, or reference), produces:

1. A short **UI brief** — layout, sections, which existing patterns are reused vs. new
2. Production-ready **code** — a Jinja2 template + CSS additions, using Spendly's existing design tokens
3. A one-line **design rationale** — how it stays on-theme while looking clean and modern

## Stack reality check (read before generating anything)

Spendly is a server-rendered **Flask + Jinja2** app. There is no React/Vue/JS framework, no component library, no build step, and no icon library — icons are inline unicode glyphs (e.g. `◈`) or hand-written SVG. "Component" here means a reusable Jinja partial or a consistent CSS class block, not a JS component. Don't introduce a framework, npm packages, JSX, Bootstrap/Tailwind, or an icon library unless the user explicitly asks for a stack change.

## Design system (reuse, don't reinvent)

Full token list, type scale, and a catalog of existing reusable classes live in `references/design-system.md` — check it before writing new CSS. Key facts to hold in mind while designing:

- **Palette**: warm paper background (`--paper`, `--paper-warm`, `--paper-card`), near-black ink text (`--ink` family), forest-green accent (`--accent`) for primary actions and positive states, warm amber (`--accent-2`) for secondary highlights, muted red (`--danger`) for errors/negative deltas.
- **Type**: `DM Serif Display` for headings and display moments (page titles, auth titles, hero), `DM Sans` for everything else.
- **Shape language**: soft rounded corners (6 / 12 / 20px scale), 1px hairline borders (`--border`), no heavy drop shadows — depth comes from borders and paper-tone shifts, not `box-shadow`.
- **Cards are the base unit**: `--paper-card` background, 1px border, `border-radius: var(--radius-md)`, generous padding (1.25–2rem).

**On "modern SaaS" requests**: interpret this as clean grid/card layout, generous whitespace, clear hierarchy, subtle hover/focus states — NOT a generic dark-mode or blue-gradient SaaS theme. Stay inside Spendly's existing palette and type system unless the user explicitly says to break from it.

## Workflow

1. **Clarify the ask.** Get the page/component name, its purpose, and what data it needs to show (e.g. "expenses list — table of date/category/amount/notes, plus a monthly total"). If given a reference screenshot or competitor link, borrow structure/layout ideas from it — not its colors or fonts; Spendly's design system stays.
2. **Check for reuse first.** Before writing new CSS, scan `references/design-system.md`'s class catalog and the existing templates (`base.html`, `login.html`, `register.html`, `landing.html`) for a pattern that already covers the need (`.auth-card`, `.feature-card`, `.form-group`/`.form-input`, `.btn-primary`/`.btn-ghost`/`.btn-submit`, the `.mock-stat` card pattern, etc). New pages should look like the same person built them.
3. **Write the UI brief** in chat before the code: layout top to bottom, which existing classes are reused, what's genuinely new and why.
4. **Generate the template**: a new file under `templates/`, starting with `{% extends "base.html" %}` and using `{% block title %}` / `{% block content %}` (add `{% block head %}` / `{% block scripts %}` only if actually needed). Follow the structural conventions in `references/conventions.md`.
5. **Generate the CSS**: new rules appended to `static/css/style.css` under a clearly commented section header matching the existing `/* ---- Section name ---- */` divider style. Use the CSS custom properties from `:root` — never hardcode a hex value that a token already covers.
6. **Add JS only if genuinely needed** (a modal, a toggle, an interactive chart). Append vanilla JS to `static/js/main.js` matching its existing style. Don't reach for JS when CSS can do it (hover states, simple show/hide, etc).
7. **Note responsiveness** using the existing breakpoints (900px, 600px) and the mobile-first adjustments already established — don't invent a new breakpoint scale.

## Output format

Always return, in this order:

1. **UI brief** — 3–6 bullets: layout/sections, reused patterns, new patterns, responsive notes
2. **Template code** — the full Jinja2 file, ready to save under `templates/`
3. **CSS additions** — the full block to append to `style.css`, clearly delimited
4. **JS additions** — only if needed

## Avoid

- Introducing a component framework, CSS framework, or icon library not already in the project
- Hardcoded colors or fonts that duplicate an existing CSS variable
- Box-shadow-heavy "generic SaaS card" styling — Spendly's depth comes from borders and paper-tone shifts, not shadows
- Dumping unstructured CSS with no section comment, or code with no brief/rationale
- Reinventing patterns that already exist (a new button style when `.btn-primary` / `.btn-ghost` / `.btn-submit` already covers it)

## Reference files

- `references/design-system.md` — full token list, type scale, spacing/radius scale, reusable class catalog
- `references/conventions.md` — Jinja2 template structure, file naming, block usage, and Flask route/`url_for` patterns to match