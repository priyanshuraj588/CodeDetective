import logging
import re
from collections import Counter

from sqlalchemy import text

from ..analysis.dependency_graph import network
from ..core.config import settings
from ..core.security import redact
from ..database.connection import Commit, Dependency, File, Repository, Symbol
from ..ingestion.indexer import digest
from ..ingestion.source_security import POLICY_VERSION


def context(db, rid):
    repo = db.get(Repository, rid)
    if not repo or repo.meta.get("source_policy") != POLICY_VERSION:
        raise ValueError("Re-index required for source filtering")
    nodes = {n.name: n.info for n in db.query(Symbol).filter_by(repo=rid)}
    edges = [e.info for e in db.query(Dependency).filter_by(repo=rid)]
    files = {f.path: f for f in db.query(File).filter_by(repo=rid)}
    if any(digest(file.body) != file.digest for file in files.values()):
        raise ValueError("Index integrity mismatch")
    commits = [c.info for c in db.query(Commit).filter_by(repo=rid)]
    return nodes, edges, files, commits


def semantic(query, nodes, files):
    from .vectors import retrieve

    if len(nodes) > 3000:
        raise ValueError("Semantic symbol limit")
    names = list(nodes)
    lines = {path: f.body.splitlines() for path, f in files.items()}
    chunks = [
        (files[n["path"]], "\n".join(lines[n["path"]][n["start"] - 1 : n["end"]])[:4000])
        for n in nodes.values()
    ]
    return [names[i] for i in retrieve(query, chunks)]


def excerpt(n, files):
    return "\n".join(files[n["path"]].body.splitlines()[n["start"] - 1 : n["end"]])


def search(db, rid, query, ctx, mode="hybrid"):
    nodes, edges, files, commits = ctx
    words = list(dict.fromkeys(re.findall(r"\w{2,}", query.lower().replace("_", " "))))[:32]
    if not words:
        return [], []
    expr = " OR ".join(f'"{w}"' for w in words)
    hits = (
        db.execute(
            text(
                "SELECT name FROM chunks WHERE chunks MATCH :q AND repo=:r ORDER BY bm25(chunks,0,4,1) LIMIT 40"
            ),
            {"r": rid, "q": expr},
        )
        .scalars()
        .all()
    )
    identifiers = set(re.findall(r"\w+", query.lower()))

    def priority(k):
        return (k.split(".")[-1].lower() not in identifiers, nodes[k]["kind"] == "module")

    hits = list(dict.fromkeys(k for k in hits if k in nodes))
    hits.sort(key=priority)
    lists = {"keyword": hits}
    if settings.embeddings and mode != "keyword":
        try:
            lists["semantic"] = semantic(redact(query), nodes, files)
        except Exception:  # noqa: BLE001 - Optional encoder failures must leave lexical retrieval usable.
            logging.getLogger(__name__).warning("Local embeddings unavailable")
    g = network(nodes, edges).to_undirected()
    words_in_query = set(query.lower().split())
    seeds = [k for k in nodes if k.split(".")[-1].lower() in words_in_query] + hits[:4]
    lists["graph"] = list(dict.fromkeys([*seeds, *(v for s in seeds for v in sorted(g[s]))]))
    matching = {
        path
        for c in commits
        if identifiers.intersection(re.findall(r"\w+", c["message"].lower()))
        - {"the", "a", "an", "for", "to", "in", "is", "of", "and"}
        for path in c["files"]
    }
    if matching:
        lists["history"] = sorted(
            (k for k, n in nodes.items() if n["path"] in matching), key=priority
        )[:20]
    # A call written in the symptom supplies independent exact-name evidence.
    calls = set(re.findall(r"\b(\w+)\s*\(", query))
    named = [
        key for key, n in nodes.items() if n["kind"] != "module" and key.split(".")[-1] in calls
    ]
    if named and mode == "hybrid":
        lists["named"] = named[:40]
    if mode != "hybrid":
        if mode not in lists:
            raise ValueError("Requested retrieval channel unavailable")
        lists = {mode: lists[mode]}
    scores = Counter()
    for ranking in lists.values():
        for i, k in enumerate(ranking, 1):
            scores[k] += 1 / (60 + i)
    revision = db.get(Repository, rid).head
    results = []
    for k, score in scores.most_common(30):
        body = excerpt(nodes[k], files)
        results.append(
            dict(
                nodes[k],
                repository_id=rid,
                commit_hash=revision,
                content_hash=digest(body),
                displayed_content_hash=digest(body[:2500]),
                truncated=len(body) > 2500,
                score=round(score, 5),
                channels=[c for c, lst in lists.items() if k in lst],
                excerpt=body[:2500],
            )
        )
    return results, list(lists)
