import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .database.connection import Job, Session

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
from .api.routes import router


@asynccontextmanager
async def lifespan(app):
    with Session.begin() as db:
        db.query(Job).filter(Job.status.in_(["running", "queued"])).update(
            {"status": "interrupted"}
        )
    yield


app = FastAPI(title="CodeDetective", lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def guard(request: Request, call_next):
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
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


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail": str(exc)[:160]}, 400)


app.include_router(router)
app.mount("/", StaticFiles(directory="frontend", html=True))
