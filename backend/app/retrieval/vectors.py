"""Persist normalized vectors, rebuilding the flat search structure from current files only."""

import math
from functools import lru_cache
from hashlib import file_digest, sha256
from pathlib import Path
from threading import Lock

from sqlalchemy import JSON, bindparam, text

from ..core.config import settings
from ..database.connection import Session
from ..ingestion.indexer import digest

lock = Lock()


def model_key():
    path = settings.embeddings.resolve(strict=True)
    checksum = sha256()
    for file in sorted(path.rglob("*")):
        if file.is_symlink():
            raise ValueError("Use a local model copy")
        if file.is_file():
            checksum.update(str(file.relative_to(path)).encode() + b"\0")
            with file.open("rb") as stream:
                checksum.update(file_digest(stream, "sha256").digest())
    return str(path), checksum.hexdigest()


@lru_cache(maxsize=1)
def encoder(key):
    path, _ = key
    if not (Path(path) / "model.safetensors").is_file():
        raise ValueError("Local safetensors snapshot required")

    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        path,
        device="cpu",
        local_files_only=True,
        trust_remote_code=False,
        model_kwargs={"use_safetensors": True},
    )


def rank(matrix, query):
    if not matrix:
        return []

    # Inner product represents cosine similarity only for normalized vectors.
    # Check dimensions and reject non-finite or distorted persisted values before FAISS.
    def valid(row):
        return len(row) == len(query) and math.isclose(math.sumprod(row, row), 1.0, abs_tol=1e-4)

    if not valid(query) or not all(valid(row) for row in matrix):
        raise ValueError("Invalid local vectors")
    try:
        import faiss
        import numpy as np
    except ImportError:
        return sorted(range(len(matrix)), key=lambda i: -math.sumprod(matrix[i], query))[:20]
    index = faiss.IndexFlatIP(len(query))
    index.add(np.asarray(matrix, dtype="float32"))
    distances, ids = index.search(np.asarray([query], dtype="float32"), len(matrix))
    return [
        int(i)
        for d, i in sorted(
            zip(distances[0], ids[0], strict=True), key=lambda pair: (-pair[0], pair[1])
        )[:20]
    ]


def retrieve(query, chunks):
    if not chunks or len(chunks) > 3000 or not lock.acquire(blocking=False):
        raise ValueError("Embedding capacity")
    try:
        path = model_key()
        model = encoder(path)
        keys = [(f.id, digest(path[1] + "\0" + body)) for f, body in chunks]
        cache = {}
        with Session() as db:
            ids = list(dict.fromkeys(k[0] for k in keys))
            statement = (
                text("SELECT file,key,embedding FROM vectors WHERE file IN :ids")
                .bindparams(bindparam("ids", expanding=True))
                .columns(embedding=JSON)
            )
            for offset in range(0, len(ids), 500):
                for file_id, key, vector in db.execute(
                    statement, {"ids": ids[offset : offset + 500]}
                ):
                    cache[file_id, key] = vector
        missing = {k: body for k, (_, body) in zip(keys, chunks, strict=True) if k not in cache}
        if missing:
            encoded = model.encode(list(missing.values()), batch_size=16, normalize_embeddings=True)
            rows = []
            for key, vector in zip(missing, encoded, strict=True):
                cache[key] = list(map(float, vector))
                rows.append({"file": key[0], "key": key[1], "v": cache[key]})
            with Session.begin() as db:
                for file_id, old_key in cache.keys() - set(keys):
                    db.execute(
                        text("DELETE FROM vectors WHERE file=:file AND key=:key"),
                        {"file": file_id, "key": old_key},
                    )
                db.execute(
                    text("INSERT OR IGNORE INTO vectors VALUES (:file,:key,:v)").bindparams(
                        bindparam("v", type_=JSON)
                    ),
                    rows,
                )
        q = model.encode([query], normalize_embeddings=True)[0]
        return rank([cache[k] for k in keys], list(map(float, q)))
    finally:
        lock.release()
