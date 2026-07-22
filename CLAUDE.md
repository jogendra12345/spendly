# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

Spendly is a personal expense-tracking web app built with Flask. It is a guided/tutorial project being built incrementally in numbered "Steps" (see comments in `app.py` and `database/db.py`) — large parts of the app are intentionally unimplemented stubs, not bugs to fix silently. Before implementing a stubbed route or file, confirm with the user whether they want it built now or want to do it themselves as part of the tutorial.

## Setup and commands

Windows machine; `python3` on PATH resolves to a broken Windows Store stub — always use `py` (Windows launcher) to create/bootstrap the venv, and use the venv's own `python`/`pip` (not `python3`) once activated.

```
py -m venv venv                        # create venv (only if venv/ doesn't exist)
source venv/Scripts/activate           # activate, Git Bash — note: `source`, not `. `, and it's Scripts/ not bin/
venv\Scripts\Activate.ps1              # activate, PowerShell
pip install -r requirements.txt        # install deps
python app.py                          # run dev server -> http://127.0.0.1:5001
pytest                                 # run tests (no tests/ dir exists yet)
```

Each Bash tool call is a fresh shell — the venv activation does not persist between separate Bash calls, so reactivate per command or chain with `&&`.

## Architecture

Standard small Flask app, everything in one `app.py` (no blueprints yet):

- `app.py` — single Flask entry point; all routes defined here with `@app.route`. Uses `render_template()` for implemented pages (`landing`, `register`, `login`, `terms`, `privacy`) and plain string placeholders for unimplemented ones (`logout`, `profile`, `expenses/add`, `expenses/<id>/edit`, `expenses/<id>/delete`).
- `database/db.py` — intended data layer (SQLite, no ORM): `get_db()` returning a connection with `row_factory` and foreign keys enabled, `init_db()` creating tables with `CREATE TABLE IF NOT EXISTS`, `seed_db()` for dev sample data. Currently an empty stub — routes do not yet import from it.
- `templates/` — Jinja2 templates. `base.html` is the shared layout (nav, footer, font/CSS links) that other templates extend via `{% block content %}`; `login.html`/`register.html` post to `/login`/`/register` with `name`/`email`/`password` fields and expect an `error` template variable for validation failures.
- `static/css/style.css` and `static/js/main.js` — hand-written CSS/JS, no frontend framework or build step.

No SQLAlchemy or other ORM — when `database/db.py` is implemented, use raw `sqlite3`. No auth library — session-based auth is expected to be hand-rolled.
