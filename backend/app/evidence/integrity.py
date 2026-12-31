"""Project evidence at both archive and read boundaries without mutating stored reports."""

from textwrap import dedent

from ..core.security import redact, valid_path
from ..ingestion.indexer import digest
from ..ingestion.source_security import MARKER, POLICY_VERSION, sanitize_source

VERSION = 1
FIELDS = (
    "evidence_id",
    "repository_id",
    "commit_hash",
    "file_path",
    "start_line",
    "end_line",
    "symbol_id",
    "evidence_type",
    "channels",
    "source_policy",
)


def _located(item, report):
    start, end = item.get("start_line"), item.get("end_line")
    path = item.get("file_path")
    return (
        isinstance(path, str)
        and valid_path(path)
        and type(start) is int
        and type(end) is int
        and 1 <= start <= end
        and bool(item.get("symbol_id"))
        and bool(item.get("repository_id"))
        and item["repository_id"] == report.get("repository_id")
        and bool(item.get("commit_hash"))
        and item["commit_hash"] == report.get("commit_hash")
    )


def _provenance(item, report, raw, current, fresh):
    checksum = digest(raw)
    if item.get("content_hash") not in (None, checksum) or (
        current and item.get("displayed_content_hash") not in (None, checksum)
    ):
        return "failed"
    if current and item.get("original_verification_status") == "failed":
        return "failed"
    if not raw or not _located(item, report) or not item.get("content_hash"):
        return "unverified"
    if not current and item["end_line"] - item["start_line"] + 1 != len(raw.split("\n")):
        return "unverified"
    if current:
        if not item.get("displayed_content_hash"):
            return "unverified"
        status = item.get("original_verification_status")
        if status in ("failed", "unverified", "unavailable"):
            return status
        if status not in ("verified", "recorded"):
            return "unverified"
        if not item.get("redacted") and item.get("original_content_hash") != checksum:
            return "failed"
        return status
    status = item.get("verification_status")
    if status == "failed":
        return "failed"
    if status != "verified source" or "integrity_version" in item:
        return "unverified"
    if MARKER in raw or item.get("redacted"):
        return "unavailable"
    return "verified" if fresh else "recorded"


def _project(item, report, fresh):
    raw = item.get("source_excerpt")
    raw = raw if isinstance(raw, str) else ""
    current = item.get("integrity_version") == VERSION
    original = _provenance(item, report, raw, current, fresh)
    # Only complete files passed the ingestion policy. A citation may be an indented
    # method or end halfway through a statement, so parsing it again can lose context.
    indexed = (fresh or current) and item.get("source_policy") == POLICY_VERSION
    snapshot = "unverified"
    if indexed and original in ("verified", "unavailable"):
        if fresh or item.get("snapshot_verification_status") == "verified":
            snapshot = "verified"
        # Check for sensitive literals again on replay. Keep the exact indentation
        # of unchanged code, including class methods.
        fragment = dedent(raw)
        clean = sanitize_source(fragment)
        shown = raw if clean == fragment else (clean if clean is not None else MARKER)
    else:
        clean = sanitize_source(raw)
        shown = MARKER if clean is None else redact(clean)
        # Free-text filtering can leave an incomplete Python fragment. Withhold
        # ambiguous leftovers on the first pass, including in legacy exports.
        if sanitize_source(shown) != shown or redact(shown) != shown:
            shown = MARKER
    masked = bool(item.get("redacted") or MARKER in shown or shown != raw)
    checksum = digest(shown)
    displayed = "redacted" if masked else original
    label = {"verified": "verified source", "recorded": "historically verified source"}.get(
        displayed, displayed
    )
    return {
        **redact({key: item[key] for key in FIELDS if key in item}),
        "integrity_version": VERSION,
        "snapshot_verification_status": snapshot,
        "original_verification_status": original,
        "displayed_verification_status": displayed,
        "verification_status": label,
        "redacted": masked,
        "source_excerpt": shown,
        "original_content_hash": checksum
        if not masked and original in ("verified", "recorded")
        else None,
        "displayed_content_hash": checksum,
        "content_hash": checksum,
    }


def project_report(report, *, fresh=False):
    """Fresh records come directly from validator.verify. Archives are never re-verified."""
    result = redact({k: v for k, v in report.items() if k != "records"})
    result["records"] = [
        _project(item, report, fresh)
        for item in report.get("records", [])
        if isinstance(item, dict)
    ]
    return result
