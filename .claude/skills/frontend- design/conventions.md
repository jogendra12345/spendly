# Spendly Template & Code Conventions

## File placement

- Templates go in `templates/<page-name>.html` (flat, no subfolders currently — e.g. `login.html`, `register.html`, `landing.html`).
- CSS lives in the single `static/css/style.css` — there is no per-page CSS file split yet, so new rules are appended to this file under a new section comment, not created as a new file.
- JS lives in `static/js/main.js` — same rule, append rather than fragment.

## Template skeleton

Every page template follows this shape:

```jinja
{% extends "base.html" %}

{% block title %}<Page Name> — Spendly{% endblock %}

{% block content %}

<section class="<page>-section">
    <div class="<page>-container">
        ...
    </div>
</section>

{% endblock %}
```

- `{% block head %}` — only used if a page needs extra `<link>`/`<meta>` beyond the shared fonts/CSS in `base.html`.
- `{% block scripts %}` — only used if a page needs a page-specific `<script>` beyond `main.js`.
- Titles follow the `<Thing> — Spendly` em-dash pattern (see `login.html`: `Sign in — Spendly`).

## Section/container naming pattern

Existing pages name their outer section and inner container after the page, e.g.:
- `.auth-section` / `.auth-container` (login, register)
- `.legal-section` / `.legal-inner` (terms, privacy)
- `.hero` / `.hero-inner`, `.features` / `.features-inner`, `.cta-section` / `.cta-inner` (landing)

Follow this `<name>-section` (outer, full-bleed, background/padding) + `<name>-inner`/`<name>-container` (inner, max-width, centered) split for new pages.

## Flask/route conventions (for reference — only relevant if also touching app.py)

- Routes are defined directly in `app.py` with `@app.route`, no blueprints yet.
- Templates are rendered with `render_template('<file>.html', ...)`.
- Links inside templates use `{{ url_for('<endpoint_name>', ...) }}`, not hardcoded paths — match this if a new template needs to link to an existing route (check `app.py` for the actual endpoint function names).
- Auth forms `POST` directly to hardcoded action paths (`/login`, `/register`) rather than `url_for` in the `<form action="...">` — matches existing `login.html`/`register.html`, follow the same pattern for consistency unless asked to change it.

## CSS section-comment style

New CSS blocks should be introduced with the same divider comment style already used throughout `style.css`:

```css
/* ------------------------------------------------------------------ */
/* <Section name>                                                      */
/* ------------------------------------------------------------------ */
```

Place new sections in a sensible position (near related sections — e.g. a new "Dashboard" section near other page-level sections, not at the very end of the file for no reason) and keep one section per logical page/component.

## Icons

No icon library is installed. Existing icon usage is a single unicode glyph (`◈` for the brand mark). For new icons, prefer:
1. A simple inline unicode glyph/symbol where one fits semantically, or
2. A small hand-written inline `<svg>` with `currentColor` strokes/fills so it inherits `--ink`/`--accent` via CSS

Don't add Font Awesome, Lucide, Heroicons, or similar unless the user explicitly asks to bring in an icon library.