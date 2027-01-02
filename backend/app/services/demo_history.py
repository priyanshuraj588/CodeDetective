"""Read the fixed synthetic pricing history without authorizing any execution."""

from functools import lru_cache
from tempfile import TemporaryDirectory
from threading import Lock

from ..analysis.git_analyzer import safe_history
from ..ingestion.git_loader import history
from ..sandbox.bisection import fixture

_gate = Lock()


def pricing_history(revision="", base=""):
    with _gate:
        return _inspect(revision, base)


@lru_cache(maxsize=36)
def _inspect(revision, base):
    with TemporaryDirectory() as root:
        revisions = [sha for sha, _ in fixture(root, None)]
        if any(ref and ref not in revisions for ref in (revision, base)):
            raise ValueError("Unknown fixture revision")
        head = revisions[-1]
        return {
            "fixture": "pricing-v1",
            "head": head,
            "commits": history(root, head),
            **safe_history(root, revision or head, head, "pricing.py", base),
        }
