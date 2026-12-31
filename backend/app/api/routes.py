import asyncio
import json
import re
import shutil

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import text

from ..agents.workflow import run
from ..analysis.dependency_graph import impact
from ..analysis.git_analyzer import changed_symbols
from ..core.config import settings
from ..core.security import redact
from ..database.connection import Commit, File, Investigation, Job, Repository, Session, session
from ..ingestion.git_loader import git, location
from ..ingestion.indexer import index
from ..llm.ollama_client import available
from ..retrieval.hybrid_search import context, search
from ..services.job_manager import pending, request_cancel, submit

router = APIRouter(prefix="/api")
DB = Depends(session)


def get(db, cls, key):
    item = db.get(cls, key)
    if not item:
        raise HTTPException(404, "Record missing")
    return item


@router.get("/health")
def health(db=DB):
    db.execute(text("SELECT count(*) FROM chunks"))
    return {
        "status": "ok",
        "model": settings.model,
        "available": available(),
        "approved": list(map(str, settings.approved)),
        "sandbox": settings.sandbox_enabled,
    }


@router.get("/repositories")
def repositories(db=DB):
    return db.query(Repository).all()


class Source(BaseModel, extra="forbid", strict=True):
    source: str = Field(min_length=1, max_length=300)


@router.post("/repositories", status_code=202)
def ingest(data: Source):
    location(data.source)
    return submit("index", index, data.source)


@router.delete("/repositories/{rid}")
def remove(rid: int, db=DB):
    if pending:
        raise HTTPException(409, "Wait for active jobs")
    repo = get(db, Repository, rid)
    if repo.source.startswith("https://"):
        path, _ = location(repo.source)
        if path.is_dir():
            shutil.rmtree(path)
    db.execute(text("DELETE FROM chunks WHERE repo=:r"), {"r": rid})
    db.delete(repo)
    db.commit()
    return {"deleted": rid}


@router.get("/repositories/{rid}/graph")
def graph(rid: int, db=DB):
    get(db, Repository, rid)
    nodes, edges, files, commits = context(db, rid)
    return {
        "nodes": list(nodes.values()),
        "edges": edges,
        "commits": commits,
        "issues": [dict(path=f.path, **i) for f in files.values() for i in f.parsed["lint"]],
    }


@router.get("/repositories/{rid}/search")
def find(rid: int, q: str = Query(min_length=1, max_length=4000), db=DB):
    get(db, Repository, rid)
    return redact(search(db, rid, q, context(db, rid))[0])


@router.get("/repositories/{rid}/impact")
def affected(rid: int, target: str, depth: int = Query(4, ge=1, le=12), db=DB):
    nodes, edges, _, commits = context(db, rid)
    return impact(nodes, edges, target, depth, commits)


@router.get("/repositories/{rid}/history")
def history(rid: int, path: str, revision: str = "", db=DB):
    repo = get(db, Repository, rid)
    if not db.query(File).filter_by(repo=rid, path=path).first():
        raise ValueError("Unknown file")
    if not re.fullmatch("[a-f0-9]{40,64}", repo.head):
        raise ValueError("Folder snapshot has no Git history")
    root, _ = location(repo.source)
    commits = [c.info for c in db.query(Commit).filter_by(repo=rid) if path in c.info["files"]]
    if revision and revision not in [c["hash"] for c in commits]:
        raise ValueError("Unknown commit")
    diff = git(
        root,
        "show",
        "--no-ext-diff",
        "--no-textconv",
        "--format=",
        revision or repo.head,
        "--",
        path,
    )
    blame = git(root, "blame", "--no-textconv", "-s", repo.head, "--", path)
    return {
        "commits": commits,
        "changed_symbols": changed_symbols(root, revision or repo.head, path),
        "diff": redact(diff.decode(errors="replace"))[:50000],
        "blame": redact(blame.decode(errors="replace"))[:50000],
    }


class Report(BaseModel, extra="forbid", strict=True):
    issue: str = Field(min_length=2, max_length=12000)
    ai: bool = False


@router.post("/repositories/{rid}/investigations", status_code=202)
def investigate(rid: int, data: Report, db=DB):
    get(db, Repository, rid)
    return submit("investigate", run, rid, data.issue, data.ai)


@router.get("/repositories/{rid}/replay")
def list_reports(rid: int, db=DB):
    return [
        {"id": r.id, "issue": redact(r.report["issue"])[:100], "status": r.report["status"]}
        for r in db.query(Investigation).filter_by(repo=rid).order_by(Investigation.id.desc())
    ]


@router.get("/reports/{key}")
def report(key: int, download: bool = False, db=DB):
    return JSONResponse(
        redact(get(db, Investigation, key).report),
        headers={"Content-Disposition": f'attachment; filename="investigation-{key}.json"'}
        if download
        else {},
    )


@router.get("/jobs/{jid}")
def job(jid: int, db=DB):
    return get(db, Job, jid)


@router.delete("/jobs/{jid}")
def cancel(jid: int):
    return {"requested": request_cancel(jid)}


@router.get("/jobs/{jid}/events")
async def events(jid: int):
    async def stream():
        previous = None
        while True:
            with Session() as db:
                j = db.get(Job, jid)
                if not j:
                    return
                payload = dict(status=j.status, **j.result)
            if payload != previous:
                yield "data: " + json.dumps(payload) + "\n\n"
                previous = payload
            if payload["status"] not in ("running", "queued"):
                return
            await asyncio.sleep(0.35)

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.post("/repositories/{rid}/navigate")
def navigate(rid: int, data: Report, db=DB):
    from ..services.navigator import roadmap

    get(db, Repository, rid)
    return roadmap(db, rid, data.issue)
