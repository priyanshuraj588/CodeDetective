import asyncio
import json
import re
import shutil
from importlib.util import find_spec
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import text

from ..agents.workflow import run
from ..analysis.dependency_graph import impact
from ..analysis.git_analyzer import safe_history
from ..core.config import settings
from ..database.connection import Commit, File, Investigation, Job, Repository, Session, session
from ..evidence.integrity import project_report
from ..ingestion.git_loader import location
from ..ingestion.indexer import digest, index
from ..ingestion.source_security import POLICY_VERSION
from ..llm.ollama_client import available
from ..retrieval.hybrid_search import context, search
from ..services.job_manager import pending, request_cancel, submit
from ..services.maintenance import remove_index
from ..services.replay import summaries
from ..services.review import markdown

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
        "disk_free_mib": shutil.disk_usage(settings.data).free // 1048576,
        "max_files": settings.max_files,
        "jobs": len(pending),
        "semantic_configured": bool(
            settings.embeddings
            and (settings.embeddings / "model.safetensors").is_file()
            and find_spec("sentence_transformers")
        ),
        "faiss_installed": bool(find_spec("faiss")),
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
    if not remove_index(db, get(db, Repository, rid)):
        raise HTTPException(409, "Wait for active jobs")
    return {"deleted": rid}


@router.get("/repositories/{rid}/source")
def source_file(rid: int, path: str = Query(max_length=1024), db=DB):
    repo = get(db, Repository, rid)
    if repo.meta.get("source_policy") != POLICY_VERSION:
        raise HTTPException(409, "Re-index required")
    file = db.query(File).filter_by(repo=rid, path=path).first()
    if not file:
        raise HTTPException(404, "Unknown indexed file")
    if digest(file.body) != file.digest:
        raise HTTPException(409, "Index integrity mismatch. Re-index required")
    return {"path": path, "body": file.body, "digest": file.digest, "head": repo.head}


@router.get("/repositories/{rid}/graph")
def graph(rid: int, db=DB):
    repo = get(db, Repository, rid)
    if repo.meta.get("source_policy") != POLICY_VERSION:
        return {"nodes": [], "edges": [], "commits": [], "issues": [], "reindex_required": True}
    nodes, edges, files, commits = context(db, rid)
    return {
        "nodes": list(nodes.values()),
        "edges": edges,
        "commits": commits,
        "issues": [dict(path=f.path, **i) for f in files.values() for i in f.parsed["lint"]],
    }


@router.get("/repositories/{rid}/search")
def find(
    rid: int,
    q: str = Query(min_length=1, max_length=4000),
    mode: Literal["hybrid", "keyword", "semantic"] = "hybrid",
    db=DB,
):
    get(db, Repository, rid)
    return search(db, rid, q, context(db, rid), mode)[0]


@router.get("/repositories/{rid}/impact")
def affected(rid: int, target: str, depth: int = Query(4, ge=1, le=12), db=DB):
    nodes, edges, _, commits = context(db, rid)
    return impact(nodes, edges, target, depth, commits)


@router.get("/repositories/{rid}/history")
def history(rid: int, path: str, revision: str = "", base: str = "", db=DB):
    repo = get(db, Repository, rid)
    if not db.query(File).filter_by(repo=rid, path=path).first():
        raise ValueError("Unknown file")
    if not re.fullmatch("[a-f0-9]{40,64}", repo.head):
        raise ValueError("Folder snapshot has no Git history")
    root, _ = location(repo.source)
    commits = [c.info for c in db.query(Commit).filter_by(repo=rid) if path in c.info["files"]]
    if any(ref and ref not in [c["hash"] for c in commits] for ref in (revision, base)):
        raise ValueError("Unknown commit")
    if repo.meta.get("source_policy") != POLICY_VERSION:
        raise HTTPException(409, "Re-index required")
    return {"commits": commits, **safe_history(root, revision or repo.head, repo.head, path, base)}


class Report(BaseModel, extra="forbid", strict=True):
    issue: str = Field(min_length=2, max_length=12000)
    ai: bool = False


@router.post("/repositories/{rid}/investigations", status_code=202)
def investigate(rid: int, data: Report, db=DB):
    get(db, Repository, rid)
    return submit("investigate", run, rid, data.issue, data.ai)


@router.get("/repositories/{rid}/replay")
def list_reports(
    rid: int,
    response: Response,
    q: str = Query("", max_length=150),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db=DB,
):
    if not q.strip():
        response.headers["X-Total-Count"] = str(
            db.query(Investigation.id).filter_by(repo=rid).count()
        )
    return summaries(db, rid, q.strip(), offset, limit)


@router.get("/reports/{key}/markdown")
def export_markdown(key: int, db=DB):
    report = project_report(get(db, Investigation, key).report)
    return PlainTextResponse(
        markdown(report),
        headers={"Content-Disposition": f'attachment; filename="investigation-{key}.md"'},
    )


@router.get("/reports/{key}")
def report(key: int, download: bool = False, db=DB):
    return JSONResponse(
        project_report(get(db, Investigation, key).report),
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


@router.get("/demo/history")
def pricing_timeline(
    revision: str = Query("", pattern="^([a-f0-9]{40})?$"),
    base: str = Query("", pattern="^([a-f0-9]{40})?$"),
):
    from ..services.demo_history import pricing_history

    return pricing_history(revision, base)
