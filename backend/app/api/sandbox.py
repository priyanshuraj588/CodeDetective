"""Demo-only sandbox endpoints. No endpoint accepts code, paths, images or command arguments."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from ..core.config import settings
from ..database.connection import Job, session
from ..sandbox.executor import authorize, status
from ..services.job_manager import submit

router = APIRouter(prefix="/api/sandbox")
DB = Depends(session)


class Approval(BaseModel, extra="forbid", strict=True):
    operation: Literal[
        "pricing-regression", "pricing-comparison", "pricing-bisect", "pricing-counterfactual"
    ]
    approved: bool
    code: str = Field(pattern=r"^[A-Za-z0-9_-]{32}$", repr=False)


router.get("/status")(status)


@router.post("/runs", status_code=202)
def start(data: Approval, request: Request):
    if not settings.sandbox_enabled or not data.approved or not request.headers.get("origin"):
        raise HTTPException(403, "Explicit local approval required")
    try:
        task = authorize(data.code, data.operation)
    except PermissionError as exc:
        raise HTTPException(403, "Invalid or expired approval") from exc
    try:
        return submit("sandbox", task)
    except ValueError as exc:
        raise HTTPException(409, "Worker busy. Generate a new approval when idle.") from exc


@router.get("/runs")
def history(db=DB):
    return db.query(Job).filter_by(kind="sandbox").order_by(Job.id.desc()).limit(25).all()
