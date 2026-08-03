# Spec: Date Range Filter

## Overview
This feature adds date-range filtering to the profile page's expense view. Today `/profile` always shows the 10 most recent transactions and all-time totals/category breakdown, with no way to narrow the view to a specific period. This step adds an optional `start`/`end` date filter (via query string, submitted through a simple GET form) that scopes the recent-transactions table, the summary stats (total spent, expense count, top category), and the category breakdown to the selected range — while defaulting to the current all-time view when no filter is applied. There is no standalone expense-list page yet (Steps 7–9 only stub out add/edit/delete), so `/profile` remains the only place this filter can apply at this stage of the roadmap.

## Depends on
- Step 1: Database setup (`expenses` table with a `date` column)
- Step 3: Login + Logout (`/profile` must be a protected, session-aware route)
- Step 4: Profile page design (recent-transactions table, summary stats, category breakdown must already exist on `/profile`)

## Routes
- `GET /profile` — modify existing route — logged-in only — now also accepts optional `start` and `end` query-string parameters (`YYYY-MM-DD`) that filter transactions, stats, and category breakdown to that inclusive date range.

No new routes.

## Database changes
No database changes. The `expenses.date` column is already `TEXT NOT NULL` stored as `YYYY-MM-DD`, which sorts and compares correctly with SQL `BETWEEN`/`>=`/`<=` for this purpose.

## Templates
- **Modify:** `templates/profile.html` — add a small date-range filter form (two `<input type="date">` fields for `start`/`end`, an "Apply" submit button, and a "Clear" link) above the "Recent transactions" section. Submits as `GET` so the filtered view is a plain, bookmarkable/shareable URL (no JS required). When a filter is active, echo the selected range back into the form's `value` attributes and show a small "Showing DATE – DATE" indicator; when inactive, show the normal all-time view.

## Files to change
- `app.py` — in the `/profile` view:
  - Read `start`/`end` from `request.args`, validate each is a well-formed `YYYY-MM-DD` date (via `datetime.strptime`); invalid values are ignored (treated as not provided) rather than raising an error.
  - If `start` is provided without `end`, filter from `start` onward (no upper bound). If `end` is provided without `start`, filter up to `end` (no lower bound). If both are provided and `start` > `end`, swap them so the range is always valid rather than returning zero rows.
  - Apply the resulting range as a parameterised `WHERE` clause (`date >= ?`, `date <= ?`, or both) to all three existing expense queries (recent transactions, total/count stats, category breakdown) so every section on the page reflects the same filtered period.
  - Pass the effective `start`/`end` values (or `None`) back to the template so the form can reflect the active filter.
- `templates/profile.html` — add the filter form and the "Showing X – Y" / "Clear filter" UI described above.
- `static/css/style.css` — add filter-form styles (reusing existing `.form-input`-style conventions where possible) and a small "active filter" indicator/pill style.

## Files to create
No new files.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — use raw sqlite3 via `get_db()`
- Parameterised queries only — never string-format SQL, including the date-range `WHERE` clause
- Passwords hashed with werkzeug (no changes to auth in this step)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- Authentication guard on `/profile` remains unchanged: check `session.get("user_id")`; if absent, `redirect(url_for("login"))`
- Malformed or nonsensical date input (bad format, `start` after `end`) must degrade gracefully — never a 500 error
- Category badges continue to use CSS classes, not inline colour styles

## Definition of done
- [ ] Visiting `/profile` with no query params behaves exactly as before (all-time totals, all-time recent transactions, all-time category breakdown)
- [ ] Visiting `/profile?start=YYYY-MM-DD&end=YYYY-MM-DD` with a range that covers some but not all seeded demo expenses shows only transactions within that range, and the total/count/top-category/breakdown numbers match a manual `SELECT ... WHERE date BETWEEN ? AND ?` check against the database
- [ ] Visiting `/profile?start=YYYY-MM-DD` alone (no `end`) filters from that date onward with no upper bound
- [ ] Visiting `/profile?end=YYYY-MM-DD` alone (no `start`) filters up to that date with no lower bound
- [ ] Visiting `/profile` with an invalid date string (e.g. `?start=not-a-date`) does not crash — the app returns HTTP 200 and falls back to the all-time view
- [ ] Visiting `/profile` with `start` after `end` does not crash and does not silently return zero rows — the range is swapped and treated as valid
- [ ] A filter applied via the form persists in the URL (query string) and is reflected back into the form's date inputs and a visible "Showing X – Y" indicator
- [ ] A "Clear filter" control returns to `/profile` with no query params and restores the all-time view
- [ ] The empty-state message (no expenses) still renders correctly when a filter range matches zero transactions
- [ ] No hex colour values appear in `profile.html` — only CSS variables
