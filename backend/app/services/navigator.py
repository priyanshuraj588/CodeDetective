import re

import httpx

from ..analysis.dependency_graph import impact
from ..core.security import github, redact
from ..retrieval.hybrid_search import context, search


def roadmap(db, rid, issue):
    if re.match(r"^\s*[a-zA-Z]+://", issue):
        match = re.fullmatch(
            r"https://github\.com/([\w-]+)/([\w.-]+)/issues/([0-9]+)", issue, re.ASCII
        )
        if not match or match[2] in (".", ".."):
            raise ValueError("Use a public GitHub issue link")
        github(issue.rsplit("/issues/", 1)[0])
        with httpx.Client(timeout=8, trust_env=False) as client:
            try:
                data = (
                    client.get(
                        f"https://api.github.com/repos/{match[1]}/{match[2]}/issues/{match[3]}"
                    )
                    .raise_for_status()
                    .json()
                )
            except httpx.HTTPError as exc:
                raise ValueError("GitHub issue unavailable") from exc
        issue = data["title"] + " " + (data.get("body") or "")[:4000]
    ctx = context(db, rid)
    nodes, edges, _, commits = ctx
    hits, _ = search(db, rid, redact(issue), ctx)
    if not hits:
        return {
            "reading": [],
            "tests": [],
            "steps": ["Add exact function names or traceback terms."],
        }
    primary = hits[0]
    related = impact(nodes, edges, primary["id"], 4, commits)
    reading = []
    for n in [primary, *related["affected"], *hits[1:5]]:
        if n["id"] not in [x["id"] for x in reading]:
            reading.append(nodes[n["id"]])
    return {
        "reading": reading[:10],
        "tests": related["tests"],
        "steps": [
            "Read the first match and identify its inputs and return value.",
            "Follow callers toward any route decorators to understand the public interface.",
            "Write a regression case for the expected behavior before changing the implementation.",
            "Review dependent tests and document how to reproduce the issue.",
        ],
    }
