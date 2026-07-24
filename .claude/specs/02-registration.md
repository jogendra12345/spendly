# Spec: Registration

## Overview
This step implements account creation for Spendly. The `/register` route currently
only renders the form on GET; there is no handler that actually creates a user.
This feature adds the `POST /register` logic that validates the submitted form,
hashes the password, inserts a new row into the `users` table, starts a session,
and redirects the new user into the app. This is the first step that makes the
data layer built in Step 01 actually reachable from a browser, and it is the
foundation every later authenticated feature (profile, expenses) depends on.

## Depends on
- Step 01 — Database setup (`database/db.py` with `get_db()`, `init_db()`,
  `seed_db()`, and the `users` table). Already complete.

## Routes
- `POST /register` — validate name/email/password, create the user, log them in, redirect to `/profile` — public
- `GET /register` — unchanged, already implemented (renders `register.html`)

## Database changes
No database changes. The existing `users` table (`id`, `name`, `email`,
`password_hash`, `created_at`) already has every column registration needs.

## Templates
- **Create:** none
- **Modify:** none. `register.html` already posts `name`/`email`/`password` to
  `/register` and already has an `{% if error %}` block for validation failures —
  no template edits are required for this step.

## Files to change
- `app.py`:
  - Import `request`, `redirect`, `url_for`, `session` from `flask`
  - Import `get_db` from `database.db` and `generate_password_hash` from `werkzeug.security`
  - Set `app.secret_key` (required for session cookies — not currently set)
  - Change `register` to accept `methods=["GET", "POST"]` and add the POST branch:
    - Read `name`, `email`, `password` from `request.form`
    - Validate all fields are present and non-empty; re-render `register.html`
      with an `error` message on failure
    - Insert the new user with a hashed password via a parameterised query
    - Catch the `sqlite3.IntegrityError` from a duplicate email and re-render
      `register.html` with an "email already registered" error
    - On success, store the new user's id in `session["user_id"]` and redirect
      to `/profile`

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
- [ ] `GET /register` still renders the form unchanged
- [ ] Submitting valid name/email/password creates a new row in `users` with a
      hashed (not plaintext) password
- [ ] Submitting an already-registered email re-renders `register.html` with
      an error and does not create a duplicate row
- [ ] Submitting with a missing field re-renders `register.html` with an error
      and does not touch the database
- [ ] A successful registration sets a session cookie and redirects to `/profile`
- [ ] App starts and runs without errors after the change
