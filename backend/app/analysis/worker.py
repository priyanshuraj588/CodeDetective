"""One bounded interpreter per untrusted input. Only the application tree is imported."""

import json
import os
import resource
import sys
from pathlib import Path
from threading import BoundedSemaphore

slots = BoundedSemaphore(2)


def isolate(operation, path, body):
    from ..core.process import bounded

    with slots:
        code, output = bounded(
            [sys.executable, "-I", "-B", str(Path(__file__).resolve())],
            env={"PATH": os.defpath},
            stdin=json.dumps([operation, path, body]).encode(),
            timeout=4,
        )
    if code:
        raise ValueError("Python parser resource limit")
    return json.loads(output)


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (192 << 20, 192 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from backend.app.analysis.ast_parser import parse
    from backend.app.ingestion.source_security import sanitize_source

    operation, path, body = json.load(sys.stdin)
    result = (
        parse(path, body)
        if operation == "parse"
        else sanitize_source(body, exclude_isolated=operation == "scan")
    )
    print(json.dumps(result))
