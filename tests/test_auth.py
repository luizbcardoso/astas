from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text

from api.auth import SETUP_KEY, digest, now, prepare_setup_code
from api.deps import SESSION_COOKIE
from api.main import app
from core.db.models import AuditEvent, LoginAttempt, Setting, User, UserSession

ORIGIN = {"Origin": "http://localhost:8080"}
EMAIL, PASSWORD = "admin@example.org", "correct horse battery"


@pytest.fixture
def client(db):
    return TestClient(app, base_url="https://testserver", headers=ORIGIN)


def setup_admin(client, code="test-setup-code", password=PASSWORD):
    return client.post("/api/admin/setup", json={"code": code, "email": EMAIL, "password": password})


def login(client, password=PASSWORD, email=EMAIL):
    return client.post("/api/admin/login", json={"email": email, "password": password})


# ---------- first visit ----------

def test_setup_only_with_the_right_code(client, db):
    assert client.get("/api/admin/setup").json() == {"required": True}
    response = setup_admin(client, code="wrong")
    assert response.status_code == 403 and response.json()["detail"] == "setup_code_invalid"
    assert db.scalar(select(User)) is None
    assert setup_admin(client).status_code == 201
    assert client.get("/api/admin/setup").json() == {"required": False}


def test_setup_only_without_users(client):
    setup_admin(client)
    response = setup_admin(client)
    assert response.status_code == 410 and response.json()["detail"] == "setup_closed"


def test_short_password_refused(client):
    response = setup_admin(client, password="short-11ch!")
    assert response.status_code == 400
    assert response.json() == {"detail": "password_too_short", "minimum": 12}


def test_generated_code_is_stored_as_hash_and_expires(client, db):
    engine = db.get_bind()
    code = prepare_setup_code(engine, configured=None)
    assert code and prepare_setup_code(engine, configured=None) is None
    stored = db.get(Setting, SETUP_KEY)
    assert stored.value == {"sha256": digest(code).hex()}
    from api import routes

    original = routes.admin_auth.configured_code
    routes.admin_auth.configured_code = lambda: None
    try:
        assert setup_admin(client, code=code).status_code == 201
    finally:
        routes.admin_auth.configured_code = original
    db.expire_all()
    assert db.get(Setting, SETUP_KEY) is None


def test_session_cookie_attributes(client, db):
    response = setup_admin(client)
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE}=")
    for attribute in ("HttpOnly", "Secure", "SameSite=strict", "Path=/", "Max-Age=604800"):
        assert attribute in cookie
    assert "Domain" not in cookie
    user = db.scalar(select(User))
    assert user.password_hash.startswith("$argon2id$")
    token = response.cookies[SESSION_COOKIE]
    assert db.get(UserSession, digest(token)) is not None


# ---------- login ----------

def test_wrong_password_and_unknown_email_look_the_same(client):
    setup_admin(client)
    client.cookies.clear()
    wrong = login(client, password="not the password")
    unknown = login(client, email="nobody@example.org")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": "invalid_credentials"}


def test_lock_after_ten_errors(client, db):
    setup_admin(client)
    client.cookies.clear()
    codes = [login(client, password=f"wrong password {n}").status_code for n in range(10)]
    assert codes == [401] * 9 + [423]
    locked = login(client)
    assert locked.status_code == 423 and 0 < locked.json()["retry_after"] <= 900
    db.execute(text("UPDATE work.login_attempt SET locked_until = now() - interval '1 second'"))
    db.commit()
    assert login(client).status_code == 200
    db.expire_all()
    assert db.scalar(select(LoginAttempt)).failures == 0
    actions = set(db.scalars(select(AuditEvent.action)))
    assert {"setup_done", "login", "account_locked"} <= actions


def test_new_token_at_every_login(client, db):
    first = setup_admin(client).cookies[SESSION_COOKIE]
    second = login(client).cookies[SESSION_COOKIE]
    assert first != second
    assert db.get(UserSession, digest(first)) is None
    assert db.get(UserSession, digest(second)) is not None


def test_expired_session_is_refused(client, db):
    setup_admin(client)
    assert client.get("/api/admin/me").status_code == 200
    db.execute(text("UPDATE work.user_session SET expires_at = now() - interval '1 second'"))
    db.commit()
    assert client.get("/api/admin/me").status_code == 401


def test_401_without_session(client):
    assert client.get("/api/admin/me").json() == {"detail": "not_authenticated"}
    for path in ("/api/admin/logout", "/api/admin/password", "/api/admin/email"):
        assert client.post(path, json={}).status_code == 401


def test_logout_ends_the_session(client):
    setup_admin(client)
    assert client.post("/api/admin/logout").status_code == 204
    assert client.get("/api/admin/me").status_code == 401


def test_state_changes_need_the_configured_origin(client):
    other = client.post("/api/admin/login", json={"email": EMAIL, "password": PASSWORD},
                        headers={"Origin": "https://evil.example"})
    assert other.status_code == 403 and other.json()["detail"] == "origin_not_allowed"
    missing = TestClient(app, base_url="https://testserver").post("/api/admin/setup", json={})
    assert missing.status_code == 403


# ---------- account settings ----------

def test_password_change(client, db):
    old = setup_admin(client).cookies[SESSION_COOKIE]
    wrong = client.post("/api/admin/password", json={"current_password": "nope", "new_password": "x" * 12})
    assert wrong.status_code == 403 and wrong.json()["detail"] == "current_password_wrong"
    short = client.post("/api/admin/password", json={"current_password": PASSWORD, "new_password": "short"})
    assert short.status_code == 400
    changed = client.post("/api/admin/password",
                          json={"current_password": PASSWORD, "new_password": "a brand new passphrase"})
    assert changed.status_code == 200
    assert changed.cookies[SESSION_COOKIE] != old
    assert db.get(UserSession, digest(old)) is None
    assert client.get("/api/admin/me").status_code == 200
    client.cookies.clear()
    assert login(client).status_code == 401
    assert login(client, password="a brand new passphrase").status_code == 200


def test_email_change(client):
    setup_admin(client)
    wrong = client.post("/api/admin/email", json={"current_password": "nope", "email": "new@example.org"})
    assert wrong.status_code == 403
    invalid = client.post("/api/admin/email", json={"current_password": PASSWORD, "email": "not-an-email"})
    assert invalid.json()["detail"] == "invalid_email"
    changed = client.post("/api/admin/email", json={"current_password": PASSWORD, "email": " New@Example.org "})
    assert changed.json()["email"] == "new@example.org"
    client.cookies.clear()
    assert login(client, email="new@example.org").status_code == 200


def test_session_lasts_seven_days(client, db):
    setup_admin(client)
    session = db.scalar(select(UserSession))
    assert timedelta(days=6, hours=23) < session.expires_at - now() <= timedelta(days=7)
