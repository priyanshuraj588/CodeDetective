from ..ingestion.indexer import digest
from ..ingestion.source_security import POLICY_VERSION


def verify(item, repo, nodes, files):
    node = nodes.get(item["symbol_id"])
    if (
        not node
        or item["file_path"] != node["path"]
        or item["commit_hash"] != repo.head
        or item["repository_id"] != repo.id
    ):
        return False
    file = files[node["path"]]
    start, end = item["start_line"], item["end_line"]
    lines = file.body.splitlines()
    if not node["start"] <= start <= end <= min(node["end"], len(lines)):
        return False
    quote = "\n".join(lines[start - 1 : end])
    return (
        file.digest == digest(file.body)
        and quote == item["source_excerpt"]
        and item["content_hash"] == digest(quote)
    )


def evidence(repo, ctx, hits):
    nodes, _, files, _ = ctx
    records = []
    remaining = 5500
    seen = set()
    for hit in hits:
        lines = files[hit["path"]].body.splitlines()
        start = hit["start"]
        end = min(start + 24, hit["end"])
        while end >= start and len("\n".join(lines[start - 1 : end])) > min(1500, remaining):
            end -= 1
        quote = "\n".join(lines[start - 1 : end])
        if not quote or quote in seen:
            continue
        item = {
            "evidence_id": f"E{len(records) + 1}",
            "repository_id": repo.id,
            "commit_hash": repo.head,
            "file_path": hit["path"],
            "start_line": start,
            "end_line": end,
            "symbol_id": hit["id"],
            "source_excerpt": quote,
            "source_policy": POLICY_VERSION,
            "content_hash": digest(quote),
            "evidence_type": "source",
            "channels": hit["channels"],
        }
        if verify(item, repo, nodes, files):
            item["redacted"] = any(
                start <= line <= end for line in files[hit["path"]].parsed.get("redacted_lines", [])
            )
            item["verification_status"] = "verified source"
            records.append(item)
            remaining -= len(quote)
            seen.add(quote)
        if len(records) >= 8:
            break
    return records
