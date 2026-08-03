# Spec: Add Expense

## Overview
This feature replaces the `/expenses/add` stub with a real form that lets a logged-in user record a new expense. It's the first write path into the `expenses` table from the UI — until now, the only expense rows in the database come from `seed_db()`. Once this ships, `/profile`'s stats, recent-transactions table, and category breakdown (Step 4/5) will reflect real user-entered data rather than only seeded demo data.

## Depends on
- Step 1: Database setup (`expenses` table with `user_id`, `amount`, `category`, `date`, `description` columns)
- Step 3: Login + Logout (session-based auth guard; `/expenses/add` must be a protected route)
- Step 4: Profile page design (the recent-transactions table, stats, and category breakdown that a newly added expense should immediately show up in)

## Routes
- `GET /expenses/add` — render the add-expense form — logged-in only (redirect to `/login` if not authenticated)
- `POST /expenses/add` — validate and insert a new expense for the current user, then redirect to `/profile` — logged-in only

## Database changes
No database changes. The existing `expenses` table (`user_id`, `amount`, `category`, `date`, `description`) already supports everything this form needs to insert.

## Templates
- **Create:** `templates/add_expense.html` — form extending `base.html` with fields for amount, category (dropdown populated from `CATEGORIES`), date, and an optional description. Reuses the `.auth-card`/`.form-group`/`.form-input`/`.btn-submit` styling already established by `register.html`/`login.html`; the category `<select>` reuses the `.form-input` class (it's a generic class selector, not input-specific) so it matches the visual style of the text fields without new CSS.
- **Modify:** `templates/profile.html` — add a visible "Add expense" link/button (e.g. near the "Recent transactions" heading) so the new route is actually reachable from the UI instead of only by typing the URL directly.

## Files to change
- `app.py` — replace the `add_expense` stub with a real view function that:
  - Redirects unauthenticated users to `/login` (same guard pattern as `/profile`)
  - On `GET`, renders `add_expense.html` with the `CATEGORIES` list for the dropdown
  - On `POST`, validates `amount` (required, must parse as a positive number), `category` (required, must be one of `CATEGORIES` — validated server-side even though the form is a `<select>`, since a raw POST could send anything), and `date` (required, must be a valid `YYYY-MM-DD` string — reuse the existing `_parse_date` helper already used by the date-range filter rather than writing a second parser)
  - `description` is optional; blank submits as `NULL`/empty, not rejected
  - On validation failure, re-renders `add_expense.html` with an `error` message and the submitted values preserved in the form fields (matching the `error`-variable convention already used by `register.html`/`login.html`)
  - On success, inserts the row via a parameterised `INSERT` scoped to `session["user_id"]` and redirects to `/profile`
- `templates/profile.html` — add the "Add expense" entry point described above.

## Files to create
- `templates/add_expense.html`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — use raw sqlite3 via `get_db()`
- Parameterised queries only — never string-format SQL
- Passwords hashed with werkzeug (no changes to auth in this step)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- Authentication guard: check `session.get("user_id")`; if absent, `redirect(url_for("login"))`
- Category must be validated against the existing `CATEGORIES` list server-side, not trusted from client input
- Amount must be validated as a positive number server-side (reject zero, negative, and non-numeric input) before insertion

## Definition of done
- [ ] `GET /expenses/add` while logged out redirects to `/login`
- [ ] `GET /expenses/add` while logged in renders a form with amount, category (dropdown of all 7 categories), date, and description fields
- [ ] Submitting valid data via `POST` inserts a new row into `expenses` for the correct `user_id` and redirects to `/profile`
- [ ] The newly added expense immediately appears in `/profile`'s recent-transactions table, total/count stats, and category breakdown after the redirect
- [ ] Submitting with a missing, zero, negative, or non-numeric amount re-renders the form with an error message and does not insert a row
- [ ] Submitting a category outside the `CATEGORIES` list (e.g. via a crafted request) is rejected with an error and does not insert a row
- [ ] Submitting with a missing or malformed date is rejected with an error message and does not insert a row
- [ ] Submitting with description left blank still succeeds (description is optional)
- [ ] An "Add expense" link/button is visible and reachable from `/profile`
- [ ] No hex colour values appear in `add_expense.html` — only CSS variables
