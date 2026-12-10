import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from api.auth import AuthError, prepare_setup_code
from api.routes import admin, admin_auth, dashboard, public
from core.config import ConfigError, get_settings
from core.db.session import get_engine
from core.log import log_event

try:
    settings = get_settings()
except ConfigError as error:
    sys.exit(str(error))


@asynccontextmanager
async def lifespan(_: FastAPI):
    token = settings.admin_setup_token
    prepare_setup_code(get_engine(), token.get_secret_value() if token else None)
    log_event("api.started")
    yield


app = FastAPI(title="ASTAS", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.include_router(public.routes)
app.include_router(dashboard.routes)
app.include_router(admin_auth.open_routes)
app.include_router(admin_auth.session_routes)
app.include_router(admin.routes)


@app.exception_handler(AuthError)
def auth_error(_: Request, error: AuthError) -> JSONResponse:
    return JSONResponse({"detail": error.code, **error.extra}, status_code=error.status)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
