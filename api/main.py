import sys

from fastapi import FastAPI

from api.routes import dashboard, public
from core.config import ConfigError, get_settings

try:
    get_settings()
except ConfigError as error:
    sys.exit(str(error))

app = FastAPI(title="ASTAS", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(public.routes)
app.include_router(dashboard.routes)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
