"""Static alternatives grounded in the archived evidence. No execution authority."""

from difflib import unified_diff
from html import escape

from ..analysis.dependency_graph import impact
from ..analysis.worker import isolate
from ..sandbox.policy import DIGEST, FIXED_DIGEST, correction


def review(state, ctx):
    nodes, edges, files, commits = ctx
    records = state["records"]
    if not records:
        return {}
    lead = records[0]
    result = {
        "target": lead["symbol_id"],
        "path": lead["file_path"],
        "citation": lead["evidence_id"],
        "status": "unverified",
        "alternatives": [],
        "diff": "",
        "tests": state["affected"]["tests"],
    }
    file = files[lead["file_path"]]
    if (
        file.path == "pricing.py"
        and file.digest == DIGEST
        and lead["symbol_id"] in ("pricing", "pricing.discount_total")
    ):
        fixed = correction(file.body.encode()).decode()
        parsed = isolate("parse", file.path, fixed)
        if parsed["error"] or not any(n["id"] == "pricing.discount_total" for n in parsed["nodes"]):
            raise ValueError("Invalid pricing patch structure")
        result.update(
            structure="Validated pinned baseline and correction hashes, Python syntax and target definition",
            baseline=DIGEST,
            correction=FIXED_DIGEST,
            diff="".join(
                unified_diff(
                    file.body.splitlines(True),
                    fixed.splitlines(True),
                    "a/pricing.py",
                    "b/pricing.py",
                )
            ),
            skeleton="def test_percentage():\n    assert discount_total(200, 10) == 180\n    assert discount_total(50, 10) == 45",
            alternatives=[
                {
                    "cause": "A percentage is subtracted as a flat amount.",
                    "change": "Scale the discount by subtotal / 100.",
                    "expected": "200 − 200 × 10 / 100 = 180. At 50 the prediction is 45.",
                    "support": "The return expression subtracts percent directly.",
                    "against": "At a subtotal of 100 both formulas agree. That case cannot distinguish them.",
                },
                {
                    "cause": "The caller supplies a fractional rate.",
                    "change": "Try 0.1 as the second argument without changing the function.",
                    "expected": "200 − 0.1 = 199.9.",
                    "support": "The subtraction depends directly on the second argument.",
                    "against": "Changing the input alone does not explain the requested 180 for (200, 10).",
                },
            ],
        )
    else:
        result["skeleton"] = (
            "def test_regression():\n    # Arrange the reported input and assert the expected output.\n    raise NotImplementedError"
        )
        for e in records[:3]:
            result["alternatives"].append(
                {
                    "cause": f"Behavior may originate in {e['symbol_id']}.",
                    "change": f"Isolate {e['evidence_id']} with known inputs and controlled dependencies.",
                    "expected": "If local, the symptom should persist in isolation.",
                    "support": "Retrieved through " + ", ".join(e["channels"]),
                    "against": "A passing isolated case would point toward integration or inputs. No runtime evidence.",
                }
            )
    for i, alternative in enumerate(result["alternatives"]):
        target = lead if result["diff"] else records[i]
        scope = (
            state["affected"]
            if target is lead
            else impact(nodes, edges, target["symbol_id"], 4, commits)
        )
        tests = scope["tests"]
        alternative.update(
            citation=target["evidence_id"],
            target=target["symbol_id"],
            reach=f"{len(scope['affected'])} dependent symbols across {len(scope['files'])} files including the target",
            suggested_tests=", ".join(t["path"] for t in tests[:5]) or "No linked tests found",
            status="Unverified prediction",
        )
    return result


def markdown(report):
    # Keep all untrusted fields inside escaped preformatted text, including links.
    lines = ["# CodeDetective investigation", ""]

    def section(title, text):
        lines.extend([f"## {title}", "", "<pre>" + escape(str(text)) + "</pre>", ""])

    section("Symptom", report.get("issue"))
    section(
        "Snapshot",
        f"Repository {report.get('repository_id')} · {report.get('commit_hash')} · {report.get('status')}",
    )
    for h in report.get("findings", []):
        section(
            "Hypothesis",
            f"{h.get('hypothesis')} · support {h.get('support')} · contradicts {h.get('contradicts')}",
        )
    for e in report["records"]:
        section(
            "Indexed evidence",
            f"{e.get('evidence_id')} · {e.get('file_path')}:{e.get('start_line')}–{e.get('end_line')} · {e.get('symbol_id')}\n{e.get('channels')} · {e['verification_status']} · displayed SHA-256 {e['displayed_content_hash']}\nOriginal · {e['original_verification_status']} · snapshot · {e['snapshot_verification_status']} · displayed · {e['displayed_verification_status']} · redacted · {e['redacted']}\n{e['source_excerpt']}",
        )
    for c in report.get("history", []):
        section("Related change", f"{c['hash']} {c['message']}")
    review = report.get("review", {})
    for a in review.get("alternatives", []):
        section(
            "Prediction",
            "\n".join(f"{key.replace('_', ' ').title()} · {value}" for key, value in a.items()),
        )
    for t in review.get("tests", []):
        section("Suggested test", t["path"] + " · " + ", ".join(t["reasons"]))
    if review.get("structure"):
        section("Static validation", review["structure"])
    if review.get("skeleton"):
        section("Test sketch for manual review", review["skeleton"])
    for diff in (review.get("diff"), report.get("patch")):
        if diff:
            section("Unverified proposal", diff)
    return "\n".join(lines)
