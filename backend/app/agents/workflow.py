import re
from typing import TypedDict

import httpx
from langgraph.graph import END, START, StateGraph

from ..analysis.dependency_graph import impact
from ..core.config import settings
from ..core.security import redact
from ..database.connection import Hypothesis, Investigation, Repository, Session
from ..evidence.integrity import project_report
from ..evidence.validator import evidence
from ..llm.ollama_client import available, generate, review
from ..retrieval.hybrid_search import context, search
from ..services.review import review as static_review


class State(TypedDict, total=False):
    query: str
    attempt: int
    records: list
    channels: list
    affected: dict
    history: list
    findings: list
    rejected: list
    patch: str
    mode: str


def run(rid, issue, ai, progress):
    issue = redact(issue)
    actions = []

    def step(name):
        progress(name)
        actions.append(name)

    with Session() as db:
        repo = db.get(Repository, rid)
        if not repo:
            raise ValueError("Repository missing")
        ctx = context(db, rid)
        nodes, edges, files, commits = ctx

        def retrieve(s):
            step("Retrieve and verify source")
            hits, channels = search(db, rid, s["query"], ctx)
            return {
                "records": evidence(repo, ctx, hits),
                "channels": channels,
                "attempt": s["attempt"] + 1,
            }

        def expand(s):
            step("Expand traceback terms")
            return {
                "query": " ".join(re.findall(r"[\w.]+(?=\.py|Error|\()", issue))
                + " "
                + re.sub(r"([a-z])([A-Z])", r"\1 \2", issue)
            }

        def trace(s):
            step("Trace callers and inspect history")
            records = s["records"]
            if not records:
                return {"affected": {}, "history": []}
            target = records[0]
            affected = impact(nodes, edges, target["symbol_id"], 4, commits)
            paths = {r["file_path"] for r in records}
            history = [
                dict(c, score=len(paths.intersection(c["files"])))
                for c in commits
                if paths.intersection(c["files"])
            ]
            return {"affected": affected, "history": sorted(history, key=lambda c: -c["score"])[:5]}

        def evaluate(s):
            step("Rank candidate locations")
            findings = []
            rejected = []
            patch = ""
            mode = "deterministic"
            for e in s["records"][:4]:
                name = e["symbol_id"]
                lint = [
                    x
                    for x in files[e["file_path"]].parsed["lint"]
                    if e["start_line"] <= x["line"] <= e["end_line"]
                ]
                reasons = list(e["channels"])
                if lint:
                    reasons.append("static diagnostic")
                if name.split(".")[-1] in issue:
                    reasons.append("named in report")
                findings.append(
                    {
                        "hypothesis": f"Check {name} for the reported behavior",
                        "support": [e["evidence_id"]],
                        "contradicts": [],
                        "origin": "location",
                        "score": len(reasons),
                        "reasons": reasons,
                        "diagnostics": lint,
                    }
                )
            if ai and findings:
                step("Request local hypothesis")
                if available():
                    try:
                        proposal = generate(issue, s["records"])
                        item, patch = review(proposal, s["records"], files)
                        findings.append(item)
                        mode = "local AI"
                    except (
                        ValueError,
                        TypeError,
                        httpx.HTTPError,
                        KeyError,
                        SyntaxError,
                        RecursionError,
                    ) as exc:
                        rejected.append(
                            f"Model output unavailable or failed validation ({type(exc).__name__})"
                        )
                else:
                    rejected.append("Local model unavailable")
            return {
                "findings": sorted(findings, key=lambda h: -h["score"]),
                "rejected": rejected,
                "patch": patch,
                "mode": mode,
            }

        graph = StateGraph(State)
        for fn in [retrieve, expand, trace, evaluate]:
            graph.add_node(fn.__name__, fn)
        graph.add_edge(START, "retrieve")
        graph.add_conditional_edges(
            "retrieve",
            lambda s: "expand" if len(s["records"]) < 2 and s["attempt"] < 2 else "trace",
        )
        graph.add_edge("expand", "retrieve")
        graph.add_edge("trace", "evaluate")
        graph.add_edge("evaluate", END)
        state = graph.compile().invoke(
            {"query": issue, "attempt": 0}, config={"recursion_limit": 8}
        )
        step("Archive report")
        report = dict(
            **state,
            review=static_review(state, files),
            issue=issue,
            commit_hash=repo.head,
            repository_id=rid,
            model=settings.model,
            ai_requested=ai,
            temperature=0,
            num_ctx=2048,
            prompt_version=1,
            actions=actions,
            retrieval={"rrf": 60, "depth": 4, "max_chars": 5500},
            test_commands=[],
            test_outputs=[],
            status="unverified" if state["findings"] else "inconclusive",
            next_steps=[
                "Compare the cited logic with expected behavior.",
                "Write a failing regression case and review affected tests.",
                "Verify any proposed change in isolation.",
            ],
        )
        report = project_report(report, fresh=True)
        record = Investigation(repo=rid, report=report)
        db.add(record)
        db.flush()
        db.add_all(Hypothesis(investigation=record.id, finding=h) for h in report["findings"])
        db.commit()
        return {"investigation": record.id}
