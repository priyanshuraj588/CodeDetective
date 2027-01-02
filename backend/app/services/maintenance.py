"""Serialize index removal with queue admission. Local source folders are never removed."""

import shutil

from sqlalchemy import text

from ..ingestion.git_loader import location
from .job_manager import lock, pending


def remove_index(db, repo):
    with lock:
        if pending:
            return False
        if repo.source.startswith("https://"):
            path, _ = location(repo.source)
            if path.is_dir():
                shutil.rmtree(path)
        db.execute(text("DELETE FROM chunks WHERE repo=:r"), {"r": repo.id})
        db.delete(repo)
        db.commit()
        return True
