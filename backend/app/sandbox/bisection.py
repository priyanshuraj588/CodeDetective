"""A disposable linear Git fixture. Only the two pinned pricing blobs are eligible."""

import os
from hashlib import sha256
from tempfile import TemporaryDirectory

from ..core.process import bounded
from .policy import DIGEST, FIXED_DIGEST, source_bytes


def fixture(directory, check):
    env = {
        "PATH": os.defpath,
        "HOME": "/nonexistent",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_ALLOW_PROTOCOL": "",
    }

    def git(*args, data=b""):
        code, out = bounded(
            ["/usr/bin/git", "-c", "core.hooksPath=/dev/null", *args],
            env=env,
            cwd=directory,
            stdin=data,
            timeout=3,
            limit=8192,
            check=check,
        )
        if code:
            raise ValueError("Cannot build pricing fixture")
        return out.strip().decode("ascii")

    git("init", "--bare", "--template=", "--object-format=sha1")
    # Fixed synthetic metadata gives the fixture stable IDs across runs.
    parent = ""
    for step, fixed in enumerate((True, True, True, False, False)):
        blob = git("hash-object", "-w", "--stdin", data=source_bytes(fixed))
        tree = git("mktree", data=f"100644 blob {blob}\tpricing.py\n".encode())
        author = f"Pricing fixture <fixture@example.invalid> {1700000000 + step} +0000"
        header = f"tree {tree}\n" + (f"parent {parent}\n" if parent else "")
        raw = f"{header}author {author}\ncommitter {author}\n\nPricing sample {step}\n"
        parent = git("hash-object", "-t", "commit", "-w", "--stdin", data=raw.encode())
    revisions = git("rev-list", "--reverse", parent).splitlines()
    if len(revisions) != 5:
        raise ValueError("Unexpected fixture history")
    return [(rev, git("rev-parse", rev + ":pricing.py")) for rev in revisions]


def bisect_demo(progress, execute):
    report = {
        "operation": "pricing-bisect",
        "outcome": "error",
        "comparison": "inconclusive",
        "probes": [],
        "cleanup": "not needed",
        "fixture": "pricing-v1",
    }
    with TemporaryDirectory() as root:
        revisions = fixture(root, progress.checkpoint)

        def probe(i):
            revision, blob = revisions[i]
            progress(f"Pricing bisection · probe {len(report['probes']) + 1} · {revision[:10]}")
            code, body = bounded(
                ["/usr/bin/git", "cat-file", "blob", blob],
                cwd=root,
                env={"PATH": os.defpath, "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"},
                timeout=3,
                limit=4096,
                check=progress.checkpoint,
            )
            checksum = sha256(body).hexdigest()
            if code or checksum not in (DIGEST, FIXED_DIGEST):
                raise ValueError("Unapproved revision")
            result = execute(progress, checksum == FIXED_DIGEST)
            report["probes"].append({**result, "revision": revision})
            report["cleanup"] = result["cleanup"]
            if result["cleanup"] != "confirmed":
                report["container"] = result.get("container")
                return None
            if result["outcome"] not in ("passed", "failed"):
                report["outcome"] = result["outcome"]
                return None
            return result["outcome"]

        lo, hi = 0, len(revisions) - 1
        if probe(lo) != "passed" or probe(hi) != "failed":
            return report
        while hi - lo > 1:
            mid = (lo + hi) // 2
            verdict = probe(mid)
            if verdict is None:
                return report
            if verdict == "passed":
                lo = mid
            else:
                hi = mid
        report.update(
            outcome="localized",
            comparison="First failing fixture revision",
            candidate=revisions[hi][0],
            last_good=revisions[lo][0],
        )
        return report
