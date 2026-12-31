"""Run a single approved demo without a bind mount, user command or shell."""

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from ..core.config import settings
from ..core.process import bounded
from ..core.security import redact
from .approval import OPERATION, consume
from .policy import DIGEST, IMAGE, LIMITS, payload, plan

ERRORS = (OSError, ValueError, OverflowError, TypeError)


def docker(args, **kwargs):
    executable = Path.home() / "bin/docker"
    if not executable.is_file():
        executable = Path("/usr/bin/docker")
    socket = f"unix:///run/user/{os.getuid()}/docker.sock"
    # Avoid inheriting registry credentials, proxy settings or a remote context.
    with TemporaryDirectory() as home:
        return bounded(
            [str(executable), "--host", socket, *args],
            env={"PATH": os.defpath, "HOME": home},
            timeout=kwargs.pop("timeout", 4),
            **kwargs,
        )


def status():
    data = {
        "enabled": settings.sandbox_enabled,
        "docker": False,
        "ready": False,
        "image": IMAGE,
        "operation": OPERATION,
        "limits": LIMITS,
        "source_hash": DIGEST,
        "reason": "Rootless Docker unavailable",
    }
    try:
        code, raw = docker(["info", "--format", "{{json .}}"])
        if code:
            return data
        info = json.loads(raw)
        if not isinstance(info, dict):
            return data
        data.update(docker=True, version=info.get("ServerVersion"), reason="Sandbox disabled")
        if not settings.sandbox_enabled:
            return data
        data["reason"] = "Rootless Docker, seccomp and cgroup v2 limits required"
        security = info.get("SecurityOptions") or []
        if not (
            "name=rootless" in security
            and "name=seccomp,profile=builtin" in security
            and info.get("CgroupDriver") == "systemd"
            and info.get("CgroupVersion") == "2"
            and all(
                info.get(k) is True
                for k in ("MemoryLimit", "SwapLimit", "PidsLimit", "CpuCfsQuota", "CpuCfsPeriod")
            )
        ):
            return data
        data["reason"] = "Pinned image missing"
        code, raw = docker(["image", "inspect", "--format", "{{json .RepoDigests}}", IMAGE])
        if code or not any(
            d.split("@")[-1] == IMAGE.split("@")[-1] for d in json.loads(raw) if isinstance(d, str)
        ):
            return data
        data["reason"] = "Demo file unavailable or changed"
        payload()
        data.update(ready=True, reason="Ready for one approved pricing check")
    except ERRORS:
        pass
    return data


def cleanup(name):
    try:
        code, _ = docker(["rm", "--force", name])
        if not code:
            return True
        code, out = docker(["ps", "-aq", "--filter", f"name=^/{name}$"])
        return code == 0 and not out.strip()
    except ERRORS:
        return False


def authorize(code):
    """Only a locally issued one-time code may mint a runnable job."""
    if not consume(code):
        raise PermissionError("Approval required")
    used = False

    def run(progress):
        nonlocal used
        if used:
            raise PermissionError("Approval spent")
        used = True
        return _execute(progress)

    return run


def _execute(progress):
    start = time.monotonic()
    result = {
        "operation": OPERATION,
        "image": IMAGE,
        "source_hash": DIGEST,
        "limits": LIMITS,
        "started": datetime.now(UTC).isoformat(),
        "outcome": "error",
        "exit_code": None,
        "output": "",
        "truncated": False,
        "cleanup": "not needed",
    }
    name, args = plan()
    created = False
    try:
        progress("Checking rootless Docker and pinned image")
        state = status()
        if not state["ready"]:
            result["output"] = state["reason"]
            return result
        script = payload()
        progress("Creating disposable container")
        created = True
        code, _ = docker(args, check=progress.checkpoint)
        if code:
            result["output"] = "Could not create restricted container"
            return result
        progress("Checking isolation and running pricing regression")
        code, out = docker(
            ["start", "--attach", "--interactive", name],
            stdin=script,
            timeout=LIMITS["seconds"],
            limit=LIMITS["output_bytes"],
            combine=True,
            check=progress.checkpoint,
        )
        text = out.decode(errors="replace")
        result.update(exit_code=code, output=redact(text))
        if "Policy verified:" in text:
            if code == 0 and "PASS: pricing regression" in text:
                result["outcome"] = "passed"
            if code == 1 and "FAIL: pricing regression" in text:
                result["outcome"] = "failed"
    except InterruptedError:
        result["outcome"] = "cancelled"
    except TimeoutError:
        result["outcome"] = "timeout"
    except OverflowError:
        result.update(
            outcome="output_limit", truncated=True, output="Output discarded at byte limit"
        )
    except (ValueError, OSError):
        result["output"] = "Sandbox unavailable or demo integrity check failed"
    finally:
        if created:
            result["cleanup"] = "confirmed" if cleanup(name) else "unconfirmed"
            if result["cleanup"] == "unconfirmed":
                result["container"] = name
        result["elapsed_ms"] = round((time.monotonic() - start) * 1000)
    return result
