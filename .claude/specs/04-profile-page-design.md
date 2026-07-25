# Spec: Profile Page Design

## Overview
This step replaces the `/profile` placeholder ("Profile page — coming in
Step 4") with a real profile page. It's the first page in Spendly that a
logged-in user actually lands on after registering or signing in, so it
needs to (a) require a valid session, redirecting anonymous visitors to
`/login`, and (b) display the signed-in user's account details (name,
email, member-since date) along with a quick summary of their expense
activity (total spent, number of expenses logged). It also fixes the
navbar, which currently shows "Sign in" / "Get started" unconditionally
even for logged-in users — this step makes it session-aware so a logged-in
user sees a way to reach their profile and log out.

## Depends on
- Step 01 — Database setup (`users` table, `expenses` table, `get_db()`).
  Already complete.
- Step 02 — Registration (`session["user_id"]` convention, `app.secret_key`).
  Already complete.
- Step 03 — Login and Logout (session start/end). Already complete.

## Routes
- `GET /profile` — show the signed-in user's name, email, member-since
  date, total amount spent, and number of expenses logged — logged-in
  only. If no `session["user_id"]` is present, redirect to `/login`.

## Database changes
No database changes. The `users` table already has `name`, `email`, and
`created_at`; the `expenses` table already has `user_id` and `amount`,
which is enough to compute a `SUM(amount)` / `COUNT(*)` summary for the
logged-in user via existing tables.

## Templates
- **Create:** `templates/profile.html` — profile card (name, email, member
  since) plus a small stats row (total spent, expense count).
- **Modify:** `templates/base.html` — the navbar currently hardcodes
  "Sign in" / "Get started" regardless of auth state. Make it session-aware:
  if `session.user_id` is set, show links to "Profile" and "Logout" instead.
  This requires passing/checking session state in the template (Flask
  templates have access to `session` by default, no extra context needed).

## Files to change
- `app.py`:
  - Replace the `profile` stub with a real view: guard on
    `session.get("user_id")` (redirect to `url_for("login")` if absent),
    look up the user by id, compute expense totals for that user via a
    parameterised query, and render `profile.html` with that data.
- `templates/base.html`:
  - Wrap the existing "Sign in" / "Get started" links in
    `{% if not session.user_id %}` and add an `{% else %}` branch linking to
    `/profile` and `/logout`.

## Files to create
- `templates/profile.html`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`

## Definition of done
- [ ] Visiting `/profile` while logged out redirects to `/login`
- [ ] Visiting `/profile` while logged in (e.g. as the seeded demo user)
      renders `profile.html` showing the correct name, email, and
      member-since date
- [ ] The profile stats row shows the correct total spent and expense count
      for that user, matching a manual `SELECT SUM(amount), COUNT(*) FROM
      expenses WHERE user_id = ?` check against the database
- [ ] The navbar shows "Sign in" / "Get started" when logged out, and
      "Profile" / "Logout" when logged in, on every page that extends
      `base.html`
- [ ] App starts and runs without errors after the change
- [ ] `/register`, `/login`, `/logout`, `/terms`, `/privacy` still behave as
      before
