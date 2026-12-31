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
    commits = [c.info for c in db.query(Commit).filter_by(repo=rid)]
    return nodes, edges, files, commits


def semantic(query, nodes, files):
    import numpy as np
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(
        str(settings.embeddings), device="cpu", local_files_only=True, trust_remote_code=False
    )
    cache = settings.data / "embeddings" / digest(str(settings.embeddings))
    cache.mkdir(parents=True, exist_ok=True)
    vectors = []
    for n in nodes.values():
        body = excerpt(n, files)
        path = cache / (digest(body) + ".npy")
        if not path.exists():
            np.save(path, model.encode(body, normalize_embeddings=True))
        vectors.append(np.load(path, allow_pickle=False))
    matrix = np.asarray(vectors, dtype="float32")
    q = model.encode([query], normalize_embeddings=True)
    try:
        import faiss

        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        ids = index.search(q, min(20, len(matrix)))[1][0]
    except ImportError:
        ids = np.argsort(-(matrix @ q[0]))[:20]
    names = list(nodes)
    return [names[i] for i in ids]


def excerpt(n, files):
    return "\n".join(files[n["path"]].body.splitlines()[n["start"] - 1 : n["end"]])


def search(db, rid, query, ctx):
    nodes, edges, files, _ = ctx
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

    hits.sort(key=priority)
    lists = {"keyword": hits}
    if settings.embeddings:
        try:
            lists["semantic"] = semantic(redact(query), nodes, files)
        except (ImportError, RuntimeError, ValueError, OSError):
            logging.getLogger(__name__).warning("Local embeddings unavailable")
    g = network(nodes, edges).to_undirected()
    words_in_query = set(query.lower().split())
    seeds = [k for k in nodes if k.split(".")[-1].lower() in words_in_query] + hits[:4]
    lists["graph"] = list(dict.fromkeys([*seeds, *(v for s in seeds for v in sorted(g[s]))]))
    scores = Counter()
    for ranking in lists.values():
        for i, k in enumerate(ranking, 1):
            scores[k] += 1 / (60 + i)
    return [
        dict(
            nodes[k],
            score=round(score, 5),
            channels=[c for c, lst in lists.items() if k in lst],
            excerpt=excerpt(nodes[k], files)[:2500],
        )
        for k, score in scores.most_common(30)
    ], list(lists)
