"""Single-admin authentication.

Argon2id with argon2-cffi's defaults (RFC 9106 low-memory profile: 64 MiB, t=3, p=4, above the OWASP minimum).
Sessions are random tokens from `secrets`; only their SHA-256 is stored. Ten wrong passwords lock the account
for 15 minutes. The setup code comes from `ADMIN_SETUP_TOKEN` or is generated once and stored as a hash.
"""
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import Engine, delete, exists, func, select, text, update
from sqlalchemy.orm import Session

from core.db.models import AuditEvent, LoginAttempt, Setting, User, UserSession
from core.log import daily_file, log_event

SESSION_DAYS = 7
MAX_FAILURES = 10
LOCK_MINUTES = 15
PASSWORD_MIN, PASSWORD_MAX = 12, 128
SETUP_KEY = "admin_setup_code"

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash("timing equaliser for unknown e-mails")


class AuthError(Exception):
    def __init__(self, code: str, status: int = 400, **extra):
        super().__init__(code)
        self.code, self.status, self.extra = code, status, extra


def digest(value: str) -> bytes:
    return hashlib.sha256(value.encode()).digest()


def now() -> datetime:
    return datetime.now(UTC)


def check_password_rules(password: str) -> None:
    if len(password) < PASSWORD_MIN:
        raise AuthError("password_too_short", minimum=PASSWORD_MIN)
    if len(password) > PASSWORD_MAX:
        raise AuthError("password_too_long", maximum=PASSWORD_MAX)


def normalize_email(email: str) -> str:
    email = email.strip().lower()
    local, _, domain = email.partition("@")
    if not local or "." not in domain or " " in email:
        raise AuthError("invalid_email")
    return email


def audit(db: Session, action: str, user_id: int | None = None, **detail) -> None:
    db.add(AuditEvent(action=action, user_id=user_id, detail=detail))
    log_event(f"admin.{action}", to=daily_file("admin"), user_id=user_id, **detail)


# ---------- first-visit setup ----------

def has_user(db: Session) -> bool:
    return db.scalar(select(exists().where(User.id.is_not(None)))) or False


def prepare_setup_code(engine: Engine, configured: str | None) -> str | None:
    """Without users and without ADMIN_SETUP_TOKEN, generates a code once, stores its hash and returns it."""
    with Session(engine) as db:
        if has_user(db) or configured:
            return None
        code = secrets.token_urlsafe(18)
        inserted = db.execute(text(
            "INSERT INTO work.setting (key, value) VALUES (:key, CAST(:value AS jsonb)) "
            "ON CONFLICT (key) DO NOTHING RETURNING key"
        ), {"key": SETUP_KEY, "value": f'{{"sha256": "{digest(code).hex()}"}}'}).scalar_one_or_none()
        db.commit()
    if inserted is None:
        log_event("admin.setup_code_kept", note="a code was generated before; see that log or set ADMIN_SETUP_TOKEN")
        return None
    log_event("admin.setup_code_generated", setup_code_for_first_visit=code)
    return code


def setup_code_matches(db: Session, code: str, configured: str | None) -> bool:
    if configured:
        return hmac.compare_digest(digest(code), digest(configured))
    stored = db.get(Setting, SETUP_KEY)
    return stored is not None and hmac.compare_digest(digest(code).hex(), stored.value["sha256"])


def create_admin(db: Session, code: str, email: str, password: str, configured: str | None) -> User:
    if has_user(db):
        raise AuthError("setup_closed", 410)
    if not setup_code_matches(db, code, configured):
        audit(db, "setup_refused")
        db.commit()
        raise AuthError("setup_code_invalid", 403)
    check_password_rules(password)
    user = User(email=normalize_email(email), password_hash=hasher.hash(password))
    db.add(user)
    db.execute(delete(Setting).where(Setting.key == SETUP_KEY))
    db.flush()
    audit(db, "setup_done", user.id)
    db.commit()
    return user


# ---------- login and sessions ----------

def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        _burn(password)
        raise AuthError("invalid_credentials", 401)
    attempt = db.get(LoginAttempt, user.id) or LoginAttempt(user_id=user.id, failures=0)
    db.add(attempt)
    if attempt.locked_until and attempt.locked_until > now():
        raise AuthError("account_locked", 423, retry_after=int((attempt.locked_until - now()).total_seconds()))
    try:
        hasher.verify(user.password_hash, password)
    except VerificationError:
        attempt.failures += 1
        attempt.last_failure_at = now()
        if attempt.failures >= MAX_FAILURES:
            attempt.failures, attempt.locked_until = 0, now() + timedelta(minutes=LOCK_MINUTES)
            audit(db, "account_locked", user.id, minutes=LOCK_MINUTES)
            db.commit()
            raise AuthError("account_locked", 423, retry_after=LOCK_MINUTES * 60) from None
        db.commit()
        raise AuthError("invalid_credentials", 401) from None
    attempt.failures, attempt.locked_until = 0, None
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(password)
    user.last_login_at = now()
    return user


def _burn(password: str) -> None:
    """Same work as a real check, so an unknown e-mail takes as long as a wrong password."""
    try:
        hasher.verify(DUMMY_HASH, password)
    except VerificationError:
        pass


def open_session(db: Session, user: User, previous_token: str | None = None) -> str:
    if previous_token:
        db.execute(delete(UserSession).where(UserSession.token_hash == digest(previous_token)))
    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=digest(token), user_id=user.id, expires_at=now() + timedelta(days=SESSION_DAYS)))
    audit(db, "login", user.id)
    db.commit()
    return token


def user_for_token(db: Session, token: str | None) -> User | None:
    if not token:
        return None
    session = db.get(UserSession, digest(token))
    if session is None or session.expires_at <= now():
        return None
    db.execute(update(UserSession).where(UserSession.token_hash == session.token_hash)
               .values(last_seen_at=func.now()))
    db.commit()
    return db.get(User, session.user_id)


def close_session(db: Session, token: str | None) -> None:
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == digest(token)))
        db.commit()


# ---------- account settings ----------

def verify_current(user: User, password: str) -> None:
    try:
        hasher.verify(user.password_hash, password)
    except VerificationError:
        raise AuthError("current_password_wrong", 403) from None


def change_password(db: Session, user: User, current: str, new: str) -> str:
    """Every session of the user ends; a new one is returned (OWASP: renew the session on password change)."""
    verify_current(user, current)
    check_password_rules(new)
    user.password_hash = hasher.hash(new)
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    audit(db, "password_changed", user.id)
    db.commit()
    return open_session(db, user)


def change_email(db: Session, user: User, current: str, email: str) -> None:
    verify_current(user, current)
    user.email = normalize_email(email)
    audit(db, "email_changed", user.id)
    db.commit()
