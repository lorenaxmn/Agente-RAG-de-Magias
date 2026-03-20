import time

from fastapi import FastAPI, Request

from app.api import router
from app.lifespan import lifespan
from app.settings import get_settings
from logging_setup import setup_logging

settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(router, prefix="/v1")
log = setup_logging()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    resp = await call_next(request)
    dur_ms = (time.perf_counter() - start) * 1000
    log.info(
        f"path={request.url.path} method={request.method} "
        f"status={resp.status_code} dur_ms={dur_ms:.1f}"
    )
    return resp
