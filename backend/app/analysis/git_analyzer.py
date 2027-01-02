"""Project history onto sanitized complete blobs before constructing diffs or blame."""

from difflib import unified_diff
from subprocess import CalledProcessError

from ..core.config import settings
from ..ingestion.git_loader import git
from .worker import isolate


def _snapshot(root, revision, path):
    spec = f"{revision}:{path}"
    try:
        if int(git(root, "cat-file", "-s", spec)) > settings.max_file:
            return None
        source = git(root, "cat-file", "blob", spec).decode()
    except CalledProcessError:
        return ""
    except UnicodeError:
        return None
    return isolate("history", path, source)


def _definitions(body, path):
    parsed = isolate("parse", path, body)
    if parsed["error"]:
        return None
    lines = body.splitlines()
    return {
        n["id"]: lines[n["start"] - 1 : n["end"]] for n in parsed["nodes"] if n["kind"] != "module"
    }


def safe_history(root, revision, head, path, base=""):
    before = _snapshot(root, base or revision + "^", path)
    after = _snapshot(root, revision, path)
    current = after if head == revision else _snapshot(root, head, path)
    changed = None
    diff = blame = "[Content withheld]"
    if before is not None and after is not None:
        old, new = _definitions(before, path), _definitions(after, path)
        if old is not None and new is not None:
            changed = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
        diff = "".join(
            unified_diff(before.splitlines(True), after.splitlines(True), "a/" + path, "b/" + path)
        )
    if current is not None:
        raw = git(root, "blame", "--no-textconv", "-s", head, "--", path)
        # Retain only the revision prefix. Never emit raw historical lines.
        hashes = [line.split(maxsplit=1)[0].decode("ascii") for line in raw.split(b"\n") if line]
        lines = current.splitlines()
        if len(hashes) == len(lines):
            blame = "\n".join(
                f"{sha} {i:4d}) {line}"
                for i, (sha, line) in enumerate(zip(hashes, lines, strict=True), 1)
            )
    return {
        "review_plan": midpoint(root, base, revision),
        "changed_symbols": changed,
        "diff": diff[:50000],
        "blame": blame[:50000],
    }


def midpoint(root, base, revision):
    """Suggest one review point only for a confirmed first-parent interval."""
    if not base or base == revision:
        return {"status": "Select two distinct endpoints to plan a static review."}
    try:
        chain = (
            git(root, "rev-list", "--first-parent", "--max-count=51", revision)
            .decode("ascii")
            .splitlines()
        )
    except (CalledProcessError, UnicodeError):
        return {"status": "First-parent history unavailable."}
    if base not in chain or not chain or chain[0] != revision:
        return {
            "status": "Base is outside the last 50 first-parent steps. Check ancestry and shallow history."
        }
    steps = chain.index(base)
    if steps == 1:
        return {
            "status": "Adjacent first-parent revisions. Inspect the selected change.",
            "steps": steps,
        }
    return {
        "status": "Review this midpoint and narrow the interval only after independently confirming behavior.",
        "steps": steps,
        "midpoint": chain[steps // 2],
    }
