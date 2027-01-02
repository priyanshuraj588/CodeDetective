"""Bound replay summaries and search only public, sanitized fields."""

from sqlalchemy import func

from ..core.security import redact
from ..database.connection import Investigation


def summaries(db, rid, query, offset, limit):
    report = Investigation.report
    rows = (
        db.query(
            Investigation.id,
            func.json_extract(report, "$.issue"),
            func.json_extract(report, "$.status"),
        )
        .filter(Investigation.repo == rid)
        .order_by(Investigation.id.desc())
    )
    if not query:
        rows = rows.offset(offset).limit(limit)
    term = query.casefold()
    result = []
    for key, issue, status in rows.yield_per(100):
        title = redact(issue or "")[:100]
        state = redact(status or "unknown")
        if term:
            if term not in f"#{key} {title} {state}".casefold():
                continue
            if offset:
                offset -= 1
                continue
        result.append({"id": key, "issue": title, "status": state})
        if len(result) == limit:
            break
    return result
