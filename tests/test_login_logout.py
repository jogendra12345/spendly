"""
Tests for Step 03 — Login and Logout (POST /login, GET /logout).

Written purely from the spec at `.claude/specs/03-login-logout.md`. These
tests describe the *expected* behavior of the login/logout feature and do
not assume anything about app.py's internals beyond:
    - POST /register (already implemented, Step 02) creates a real user
      from `name`/`email`/`password` form fields, used here only as a way
      to get a known account with a known plaintext password onto the
      client so login can be exercised.
    - GET  /login  renders login.html (unchanged by this step).
    - POST /login  reads `email`/`password` from request.form, verifies
      against the stored password_hash, sets session["user_id"] on
      success, and redirects to /profile.
    - GET  /logout clears the session and redirects to "/".

Isolation strategy: each test monkeypatches `database.db.DB_PATH` to a
fresh file inside pytest's per-test `tmp_path` *before* importing app.py,
and force-reimports the `app` module fresh for every test. This matters
because app.py runs `init_db()` / `seed_db()` at import time inside an
app context — reusing a cached `app` module across tests would mean every
test after the first shares one real (or stale) database.
"""

import sys
from urllib.parse import urlparse

import pytest

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

REGISTER_NAME = "Test User"
REGISTER_EMAIL = "testuser@example.com"
REGISTER_PASSWORD = "correct-horse-battery-staple"  # >= 8 chars, satisfies register's rule

WRONG_PASSWORD = "not-the-right-password"
UNREGISTERED_EMAIL = "nobody-signed-up@example.com"

GENERIC_LOGIN_ERROR = "Invalid email or password"


@pytest.fixture
def app(tmp_path, monkeypatch):
    """A fresh Flask app instance backed by an isolated, throwaway SQLite file."""
    from database import db as db_module

    db_path = tmp_path / "test_login_logout.db"
    monkeypatch.setattr(db_module, "DB_PATH", db_path)

    # app.py calls init_db()/seed_db() at import time, so it must be
    # (re)imported *after* DB_PATH is patched. Drop any cached copy first
    # so this test gets its own fresh module/app object.
    sys.modules.pop("app", None)
    import app as app_module

    app_module.app.config.update({"TESTING": True})

    yield app_module.app

    sys.modules.pop("app", None)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db_conn(app):
    """A direct connection to the same isolated DB the app under test is using."""
    from database.db import get_db

    conn = get_db()
    yield conn
    conn.close()


def _register(client, name=REGISTER_NAME, email=REGISTER_EMAIL, password=REGISTER_PASSWORD):
    return client.post(
        "/register",
        data={"name": name, "email": email, "password": password},
        follow_redirects=False,
    )


@pytest.fixture
def registered_user(client, db_conn):
    """Create a real account via the app's own register flow, return its DB row."""
    resp = _register(client)
    assert resp.status_code in (200, 302), (
        "Precondition failed: registration request itself did not succeed "
        f"(got {resp.status_code}); cannot test login without a real account"
    )

    user = db_conn.execute(
        "SELECT * FROM users WHERE email = ?", (REGISTER_EMAIL,)
    ).fetchone()
    assert user is not None, "Precondition failed: registration did not create a user row"

    # register() itself logs the client in — clear that so tests using this
    # fixture start from a logged-out state and can validate login behavior
    # in isolation.
    with client.session_transaction() as sess:
        sess.clear()

    return user


def _redirect_path(response):
    """Normalize a Location header (absolute or relative) down to its path."""
    location = response.headers.get("Location")
    assert location, "Expected a redirect Location header"
    return urlparse(location).path


def _session_user_id(client):
    with client.session_transaction() as sess:
        return sess.get("user_id")


# ---------------------------------------------------------------------------
# GET /login — unchanged
# ---------------------------------------------------------------------------

class TestGetLogin:
    def test_get_login_returns_200(self, client):
        resp = client.get("/login")
        assert resp.status_code == 200, "GET /login must render the login form"

    def test_get_login_renders_form_with_email_and_password_fields(self, client):
        resp = client.get("/login")
        assert b'name="email"' in resp.data, "login.html must have an email input"
        assert b'name="password"' in resp.data, "login.html must have a password input"

    def test_get_login_has_no_error_by_default(self, client):
        resp = client.get("/login")
        assert GENERIC_LOGIN_ERROR.encode() not in resp.data, (
            "A fresh GET /login should not display a login error"
        )

    def test_get_login_does_not_set_session(self, client):
        client.get("/login")
        assert _session_user_id(client) is None, (
            "Merely viewing the login form must not start a session"
        )


# ---------------------------------------------------------------------------
# POST /login — success
# ---------------------------------------------------------------------------

class TestLoginSuccess:
    def test_correct_credentials_redirects_to_profile(self, client, registered_user):
        resp = client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": REGISTER_PASSWORD},
            follow_redirects=False,
        )
        assert resp.status_code == 302, "Successful login must redirect (302)"
        assert _redirect_path(resp) == "/profile", (
            "Successful login must redirect to /profile"
        )

    def test_correct_credentials_sets_session_user_id(self, client, registered_user):
        client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": REGISTER_PASSWORD},
            follow_redirects=False,
        )
        assert _session_user_id(client) == registered_user["id"], (
            "Successful login must store the logged-in user's id in session['user_id']"
        )

    def test_login_is_case_sensitive_on_password(self, client, registered_user):
        # Sanity guard: a near-miss password must not be treated as correct.
        resp = client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": REGISTER_PASSWORD.upper()},
            follow_redirects=False,
        )
        assert resp.status_code == 200, "A wrong-case password must not log the user in"
        assert _session_user_id(client) is None


# ---------------------------------------------------------------------------
# POST /login — unregistered email (no user enumeration)
# ---------------------------------------------------------------------------

class TestLoginUnregisteredEmail:
    def test_unregistered_email_rerenders_login_with_generic_error(self, client):
        resp = client.post(
            "/login",
            data={"email": UNREGISTERED_EMAIL, "password": "whatever12"},
            follow_redirects=False,
        )
        assert resp.status_code == 200, (
            "Login with an unregistered email must re-render login.html, not redirect"
        )
        assert GENERIC_LOGIN_ERROR.encode() in resp.data, (
            "Login with an unregistered email must show the generic "
            f"'{GENERIC_LOGIN_ERROR}' error"
        )

    def test_unregistered_email_does_not_set_session(self, client):
        client.post(
            "/login",
            data={"email": UNREGISTERED_EMAIL, "password": "whatever12"},
            follow_redirects=False,
        )
        assert _session_user_id(client) is None, (
            "A failed login must never set session['user_id']"
        )


# ---------------------------------------------------------------------------
# POST /login — wrong password for a real account
# ---------------------------------------------------------------------------

class TestLoginWrongPassword:
    def test_wrong_password_rerenders_login_with_generic_error(self, client, registered_user):
        resp = client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": WRONG_PASSWORD},
            follow_redirects=False,
        )
        assert resp.status_code == 200, (
            "Login with a wrong password must re-render login.html, not redirect"
        )
        assert GENERIC_LOGIN_ERROR.encode() in resp.data, (
            f"Login with a wrong password must show the generic '{GENERIC_LOGIN_ERROR}' error"
        )

    def test_wrong_password_does_not_set_session(self, client, registered_user):
        client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": WRONG_PASSWORD},
            follow_redirects=False,
        )
        assert _session_user_id(client) is None

    def test_wrong_password_error_is_indistinguishable_from_unregistered_email_error(
        self, client, registered_user
    ):
        """
        Core anti-enumeration requirement: a wrong password on a real account
        and a login attempt against a nonexistent account must produce the
        exact same error text, so an attacker cannot tell which case occurred.
        """
        wrong_password_resp = client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": WRONG_PASSWORD},
            follow_redirects=False,
        )

        unregistered_resp = client.post(
            "/login",
            data={"email": UNREGISTERED_EMAIL, "password": WRONG_PASSWORD},
            follow_redirects=False,
        )

        assert wrong_password_resp.status_code == unregistered_resp.status_code == 200
        assert GENERIC_LOGIN_ERROR.encode() in wrong_password_resp.data
        assert GENERIC_LOGIN_ERROR.encode() in unregistered_resp.data


# ---------------------------------------------------------------------------
# POST /login — missing / empty fields
# ---------------------------------------------------------------------------

class TestLoginValidation:
    def test_missing_email_field_rerenders_login_with_error(self, client, registered_user):
        resp = client.post(
            "/login",
            data={"password": REGISTER_PASSWORD},
            follow_redirects=False,
        )
        assert resp.status_code == 200, (
            "Missing email must re-render login.html, not redirect"
        )
        assert _session_user_id(client) is None

    def test_missing_password_field_rerenders_login_with_error(self, client, registered_user):
        resp = client.post(
            "/login",
            data={"email": REGISTER_EMAIL},
            follow_redirects=False,
        )
        assert resp.status_code == 200, (
            "Missing password must re-render login.html, not redirect"
        )
        assert _session_user_id(client) is None

    def test_empty_string_email_and_password_rerenders_login_with_error(self, client):
        resp = client.post(
            "/login",
            data={"email": "", "password": ""},
            follow_redirects=False,
        )
        assert resp.status_code == 200, (
            "Blank email/password must re-render login.html, not redirect"
        )
        assert _session_user_id(client) is None

    def test_missing_fields_do_not_log_in_even_a_real_account(self, client, registered_user):
        # Guards against a validation bug that accidentally treats an
        # empty/missing field as "matches" for a real user.
        resp = client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": ""},
            follow_redirects=False,
        )
        assert resp.status_code == 200
        assert _session_user_id(client) is None


# ---------------------------------------------------------------------------
# GET /logout
# ---------------------------------------------------------------------------

class TestLogout:
    def _login(self, client, registered_user):
        client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": REGISTER_PASSWORD},
            follow_redirects=False,
        )
        assert _session_user_id(client) == registered_user["id"], (
            "Precondition failed: login before logout did not establish a session"
        )

    def test_logout_redirects_to_landing_page(self, client, registered_user):
        self._login(client, registered_user)

        resp = client.get("/logout", follow_redirects=False)

        assert resp.status_code == 302, "GET /logout must redirect"
        assert _redirect_path(resp) == "/", "GET /logout must redirect to the landing page (/)"

    def test_logout_clears_session_user_id(self, client, registered_user):
        self._login(client, registered_user)

        client.get("/logout", follow_redirects=False)

        assert _session_user_id(client) is None, (
            "GET /logout must clear session['user_id']"
        )

    def test_logout_then_login_again_still_works(self, client, registered_user):
        """The session must be genuinely reusable after a logout, not left half-broken."""
        self._login(client, registered_user)
        client.get("/logout", follow_redirects=False)
        assert _session_user_id(client) is None

        resp = client.post(
            "/login",
            data={"email": REGISTER_EMAIL, "password": REGISTER_PASSWORD},
            follow_redirects=False,
        )
        assert resp.status_code == 302
        assert _redirect_path(resp) == "/profile"
        assert _session_user_id(client) == registered_user["id"]
