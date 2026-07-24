# Spec: Login and Logout

## Overview
This step implements signing in and signing out for Spendly. The `/login`
route currently only renders the form on GET, and `/logout` is still a
placeholder string. This feature adds the `POST /login` handler that looks up
the submitted email, verifies the password against the stored hash, and
starts a session — mirroring the account-creation flow built in Step 02 — and
implements `/logout` to end that session. Together with registration, this
completes the authentication loop that every later feature (profile,
expenses) will require a logged-in user for.

## Depends on
- Step 01 — Database setup (`users` table, `get_db()`). Already complete.
- Step 02 — Registration (`POST /register`, `app.secret_key`, session usage
  pattern). Already complete — login reuses the same `session["user_id"]`
  convention registration established.

## Routes
- `POST /login` — verify email/password, start session, redirect to `/profile` — public
- `GET /login` — unchanged, already implemented (renders `login.html`)
- `GET /logout` — clear the session, redirect to `/` (landing page) — logged-in

## Database changes
No database changes. Login only needs to `SELECT` from the existing `users`
table (`email`, `password_hash`); logout touches no tables at all.

## Templates
- **Create:** none
- **Modify:** none. `login.html` already posts `email`/`password` to `/login`
  and already has an `{% if error %}` block for validation failures — no
  template edits are required for this step.

## Files to change
- `app.py`:
  - Import `check_password_hash` from `werkzeug.security` (alongside the
    existing `generate_password_hash` import)
  - Change `login` to accept `methods=["GET", "POST"]` and add the POST branch:
    - Read `email`, `password` from `request.form`
    - Validate both fields are present and non-empty; re-render `login.html`
      with an error on failure
    - Look up the user by email via a parameterised `SELECT`
    - If no user is found, or `check_password_hash` fails against the stored
      `password_hash`, re-render `login.html` with a single generic error
      (e.g. "Invalid email or password") — do not reveal whether the email
      exists, to avoid user enumeration
    - On success, store the user's id in `session["user_id"]` and redirect
      to `/profile`
  - Replace the `logout` placeholder body with logic that clears the session
    (`session.clear()` or `session.pop("user_id", None)`) and redirects to `/`

## Files to create
None.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`

## Definition of done
- [ ] `GET /login` still renders the form unchanged
- [ ] Submitting a registered email with the correct password logs the user
      in (sets a session cookie) and redirects to `/profile`
- [ ] Submitting an unregistered email re-renders `login.html` with a generic
      "Invalid email or password" error
- [ ] Submitting a registered email with the wrong password re-renders
      `login.html` with the same generic error (no distinction from the case above)
- [ ] Submitting with a missing field re-renders `login.html` with an error
      and performs no database lookup
- [ ] Visiting `/logout` clears the session and redirects to `/`
- [ ] App starts and runs without errors after the change
