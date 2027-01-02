import os
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .database.connection import Job, Session

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
from .api.routes import router
from .api.sandbox import router as sandbox_router
from .sandbox.approval import exclusive
from .sandbox.executor import reconcile
from .services.job_manager import drain


@asynccontextmanager
async def lifespan(app):
    # A second process must never mark a live worker's jobs interrupted.
    with exclusive("server.lock"):
        app.state.cleanup_ok = reconcile()
        with Session.begin() as db:
            db.query(Job).filter(Job.status.in_(["running", "queued"])).update(
                {"status": "interrupted"}
            )
        try:
            yield
        finally:
            drain()


app = FastAPI(title="CodeDetective", lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def guard(request: Request, call_next):
    headers = request.headers
    if len(headers.getlist("host")) != 1 or not re.fullmatch(
        r"(localhost|127\.0\.0\.1)(:[0-9]{1,5})?", headers["host"]
    ):
        return JSONResponse({"detail": "Invalid host"}, 400)
    if len(headers.getlist("origin")) > 1 or headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "Invalid origin"}, 403)
    if request.method == "POST":
        size = headers.get("content-length", "")
        if (
            not re.fullmatch("[0-9]{1,6}", size)
            or int(size) > 65536
            or "transfer-encoding" in headers
        ):
            return JSONResponse({"detail": "Body must have a length up to 64 KiB"}, 413)
        if headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "JSON required"}, 415)
    origin = request.headers.get("origin")
    if origin is not None and origin != str(request.base_url).rstrip("/"):
        return JSONResponse({"detail": "Invalid origin"}, 403)
    if request.method not in ("GET", "HEAD") and request.headers.get("x-codedetective") != "1":
        return JSONResponse({"detail": "Missing request header"}, 403)
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        }
    )
    return response


@app.exception_handler(OverflowError)
@app.exception_handler(TimeoutError)
@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Invalid input or resource limit exceeded"}, 400)


@app.exception_handler(RequestValidationError)
async def validation(request, exc):
    return JSONResponse({"detail": "Invalid request fields"}, 422)


app.include_router(router)
app.include_router(sandbox_router)
app.mount("/", StaticFiles(directory="frontend", html=True))
