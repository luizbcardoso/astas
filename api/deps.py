from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from api.auth import user_for_token
from core.config import get_settings
from core.db.models import User
from core.db.session import get_sessionmaker

SESSION_COOKIE = "__Host-astas_session"


def get_db() -> Iterator[Session]:
    with get_sessionmaker()() as session:
        yield session


def same_origin(request: Request) -> None:
    """State-changing admin routes accept only the configured origin (OWASP CSRF cheat sheet)."""
    origin = request.headers.get("origin")
    if origin != get_settings().public_origin.rstrip("/"):
        raise HTTPException(403, detail="origin_not_allowed")


def current_user(request: Request, db: Annotated[Session, Depends(get_db)]) -> User:
    user = user_for_token(db, request.cookies.get(SESSION_COOKIE))
    if user is None:
        raise HTTPException(401, detail="not_authenticated")
    return user


Db = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(current_user)]
