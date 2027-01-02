import json
import os
import shutil
import sys
from hashlib import sha256
from pathlib import Path

from sqlalchemy import text

from ..analysis.coverage_map import coverage_links
from ..analysis.dependency_graph import resolve
from ..analysis.worker import isolate
from ..core.config import settings
from ..core.process import bounded
from ..database.connection import Commit, Dependency, File, Repository, Revision, Session, Symbol
from .file_scanner import scan
from .git_loader import git, history, location
from .source_security import MARKER, POLICY_VERSION


def digest(body):
    return sha256(body.encode()).hexdigest()


def analyze(path, body):
    parsed = isolate("parse", path, body)
    code, output = bounded(
        [
            str(Path(sys.executable).with_name("ruff")),
            "check",
            "--no-cache",
            "--isolated",
            "--output-format=json",
            "--stdin-filename",
            "./" + path,
            "-",
        ],
        stdin=body.encode(),
        env={"PATH": os.defpath, "HOME": "/nonexistent"},
        timeout=5,
    )
    if code not in (0, 1):
        raise ValueError("Static analysis failed")
    parsed["lint"] = [
        {"line": x["location"]["row"], "code": x["code"], "message": x["message"]}
        for x in json.loads(output)[:30]
    ]
    return parsed


def index(source, progress):
    if shutil.disk_usage(settings.data).free < settings.disk_reserve:
        raise ValueError("Low disk space")
    progress("Opening repository")
    path, remote = location(source, True, getattr(progress, "checkpoint", None))
    committed = remote or ((path / ".git").is_dir() and not (path / ".git").is_symlink())
    head = (
        git(path, "rev-parse", "--verify", "HEAD^{commit}").decode().strip() if committed else None
    )
    diagnostics = []
    files = scan(path, committed, head, progress, diagnostics)
    hashes = {k: digest(v) for k, v in files.items()}
    head_id = head or "snapshot-" + digest(json.dumps(hashes, sort_keys=True))
    commits = history(path, head)
    with Session() as db:
        repo = db.query(Repository).filter_by(source=source).first()
        old = {f.path: f for f in db.query(File).filter_by(repo=repo.id)} if repo else {}
        unchanged = {
            name
            for name, f in old.items()
            if hashes.get(name) == f.digest
            and f.body == files.get(name)
            and repo.meta.get("source_policy") == POLICY_VERSION
        }
        parsed = {}
        for i, (name, body) in enumerate(files.items()):
            if i % 10 == 0:
                progress(f"Analyzing {i + 1}/{len(files)}")
            parsed[name] = old[name].parsed if name in unchanged else analyze(name, body)
            parsed[name]["redacted_lines"] = [
                j for j, line in enumerate(body.splitlines(), 1) if MARKER in line
            ]
        if sum(len(v["nodes"]) + len(v["refs"]) for v in parsed.values()) > 100_000:
            raise ValueError("Graph limit exceeded")
        nodes, edges = resolve(parsed.values())
        coverage = coverage_links(source, head_id, files)
        nodes = {
            k: dict(
                n,
                covered_by=sorted(
                    {
                        test
                        for line, tests in coverage.get(n["path"], {}).items()
                        if n["start"] <= line <= n["end"]
                        for test in tests
                    }
                ),
            )
            for k, n in nodes.items()
        }
        if len(nodes) != sum(len(p["nodes"]) for p in parsed.values()):
            raise ValueError("Ambiguous Python module names")
        progress("Saving graph and search index")
        if not repo:
            repo = Repository(source=source)
            db.add(repo)
            db.flush()
        rid = repo.id
        if repo.head != head_id:
            db.add(Revision(repo=rid, head=head_id, manifest=hashes))
        repo.head = head_id
        repo.meta = {
            "language": "Python",
            "source_policy": POLICY_VERSION,
            "scan_diagnostics": diagnostics,
            "files": len(files),
            "symbols": len(nodes),
            "edges": len(edges),
            "unresolved": sum(not e["resolved"] for e in edges),
            "issues": sum(len(p["lint"]) for p in parsed.values()),
        }
        for cls in (Dependency, Commit, Symbol):
            db.query(cls).filter_by(repo=rid).delete()
        for name, f in old.items():
            if name not in unchanged:
                for n in f.parsed["nodes"]:
                    db.execute(
                        text("DELETE FROM chunks WHERE repo=:r AND name=:n"),
                        {"r": rid, "n": n["id"]},
                    )
                db.delete(f)
        for name, body in files.items():
            if name in unchanged:
                continue
            db.add(File(repo=rid, path=name, digest=hashes[name], body=body, parsed=parsed[name]))
            lines = body.splitlines()
            for n in parsed[name]["nodes"]:
                db.execute(
                    text("INSERT INTO chunks VALUES (:r,:n,:b)"),
                    {"r": rid, "n": n["id"], "b": "\n".join(lines[n["start"] - 1 : n["end"]])},
                )
        db.add_all(Symbol(repo=rid, name=k, info=n) for k, n in nodes.items())
        db.add_all(Dependency(repo=rid, info=e) for e in edges)
        db.add_all(Commit(repo=rid, info=c) for c in commits)
        if hasattr(progress, "checkpoint"):
            progress.checkpoint()
        db.commit()
        return {"repository": rid}
