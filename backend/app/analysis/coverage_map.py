import json

from ..core.config import settings
from .ast_parser import is_test


def coverage_links(source, head, files):
    """Read a trusted developer-supplied coverage json --show-contexts export."""
    path = settings.coverage.get(source)
    if not path or path.stat().st_size > 8_000_000:
        return {}
    data = json.loads(path.read_text())
    if data.get("commit_hash") != head:
        return {}
    mapping = {}
    for name, detail in data["files"].items():
        if name not in files:
            continue
        for line, contexts in detail.get("contexts", {}).items():
            tests = {ctx.split("::")[0] for ctx in contexts}
            hits = sorted(t for t in tests if t in files and is_test(t))
            if hits:
                mapping.setdefault(name, {})[int(line)] = hits
    return mapping
