"""Admin account routes. Errors are codes (`detail`); the web app translates them.

`get_db` is cached per request, so `current_user` and the route share one session.
"""
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from api import auth
from api.deps import SESSION_COOKIE, Admin, Db, current_user, same_origin
from core.config import get_settings
from core.db.models import User

open_routes = APIRouter(prefix="/api/admin")
session_routes = APIRouter(prefix="/api/admin", dependencies=[Depends(current_user)])


class Setup(BaseModel):
    code: str
    email: str
    password: str


class Login(BaseModel):
    email: str
    password: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


class EmailChange(BaseModel):
    current_password: str
    email: str


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(SESSION_COOKIE, token, max_age=auth.SESSION_DAYS * 86400, path="/", secure=True,
                        httponly=True, samesite="strict")


def configured_code() -> str | None:
    token = get_settings().admin_setup_token
    return token.get_secret_value() if token else None


def me(user: User) -> dict:
    return {"email": user.email, "last_login_at": user.last_login_at}


@open_routes.get("/setup")
def setup_status(db: Db) -> dict:
    return {"required": not auth.has_user(db)}


@open_routes.post("/setup", dependencies=[Depends(same_origin)], status_code=201)
def setup(body: Setup, response: Response, db: Db) -> dict:
    user = auth.create_admin(db, body.code, body.email, body.password, configured_code())
    set_session_cookie(response, auth.open_session(db, user))
    return me(user)


@open_routes.post("/login", dependencies=[Depends(same_origin)])
def login(body: Login, request: Request, response: Response, db: Db) -> dict:
    user = auth.authenticate(db, body.email, body.password)
    set_session_cookie(response, auth.open_session(db, user, request.cookies.get(SESSION_COOKIE)))
    return me(user)


@session_routes.get("/me")
def who(user: Admin) -> dict:
    return me(user)


@session_routes.post("/logout", dependencies=[Depends(same_origin)], status_code=204)
def logout(request: Request, response: Response, db: Db) -> None:
    auth.close_session(db, request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="strict")


@session_routes.post("/password", dependencies=[Depends(same_origin)])
def password(body: PasswordChange, response: Response, user: Admin, db: Db) -> dict:
    set_session_cookie(response, auth.change_password(db, user, body.current_password, body.new_password))
    return {"changed": True}


@session_routes.post("/email", dependencies=[Depends(same_origin)])
def email(body: EmailChange, user: Admin, db: Db) -> dict:
    auth.change_email(db, user, body.current_password, body.email)
    return me(user)
