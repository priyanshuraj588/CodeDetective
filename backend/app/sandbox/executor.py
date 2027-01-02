"""Run a single approved demo without a bind mount, user command or shell."""

import json
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from ..core.config import settings
from ..core.process import bounded
from ..core.security import redact
from .approval import BISECT, COMPARE, COUNTER, OPERATION, consume, exclusive
from .bisection import bisect_demo
from .policy import DIGEST, FIXED_DIGEST, IMAGE, LIMITS, payload, plan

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
        "command": (
            "CD_DATA=data/completion-demo CD_SANDBOX_ENABLED=true "
            if settings.data == Path("data/completion-demo")
            else ""
        )
        + ".venv/bin/python -m backend.app.sandbox.approval",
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
        code, out = docker(
            [
                "ps",
                "-aq",
                "--filter",
                f"name=^/{name}$" if name.startswith("codedetective-") else f"id={name}",
            ]
        )
        return code == 0 and not out.strip()
    except ERRORS:
        return False


def recover():
    """Retry only a locally journalled name with the expected Docker label."""
    journal = settings.data / ".active-demo"
    if not journal.exists():
        return True
    if journal.is_symlink() or journal.stat().st_size > 64:
        return False
    name = journal.read_text()
    if not re.fullmatch(r"codedetective-[a-f0-9]{32}", name):
        return False
    code, raw = docker(
        [
            "ps",
            "-a",
            "--no-trunc",
            "--filter",
            f"name=^/{name}$",
            "--format",
            '{{.ID}} {{.Names}} {{.Label "io.codedetective.demo"}}',
        ]
    )
    if code:
        return False
    if raw.strip():
        parts = raw.decode().split()
        if (
            len(parts) != 3
            or parts[1:] != [name, "pricing-v1"]
            or not re.fullmatch("[a-f0-9]{12,64}", parts[0])
            or not cleanup(parts[0])
        ):
            return False
    journal.unlink(missing_ok=True)
    return True


def reconcile():
    try:
        if settings.sandbox_enabled:
            with exclusive("runner.lock"):
                return recover()
    except ERRORS:
        return False
    return True


def authorize(code, operation=OPERATION):
    """Only a locally issued one-time code may mint a runnable job."""
    if operation not in (COMPARE, OPERATION, BISECT, COUNTER) or not consume(code, operation):
        raise PermissionError("Approval required")
    used = False
    guard = Lock()

    def run(progress):
        nonlocal used
        with guard:
            if used:
                raise PermissionError("Approval spent")
            used = True
        with exclusive("runner.lock"):
            if not recover():
                raise ValueError("Previous cleanup pending")
            if operation == BISECT:
                return bisect_demo(progress, _execute)
            before = _execute(progress)
            if operation == OPERATION:
                return before
            before["operation"] = operation
            before["comparison"] = "inconclusive"
            if before["outcome"] == "failed" and before["cleanup"] == "confirmed":
                if operation == COUNTER:
                    after = _execute(progress, fractional=True)
                    before["after"] = after
                    before["prediction"] = "Fractional input alone yields 199.9 instead of 180"
                    if (
                        after["cleanup"] == "confirmed"
                        and after["outcome"] == "failed"
                        and "expected 180, got 199.9" in after["output"]
                    ):
                        before["comparison"] = (
                            "Prediction observed · input change did not fix this case"
                        )
                    return before
                after = _execute(progress, True)
                before["after"] = after
                before["comparison"] = (
                    "regression passed after correction"
                    if after["outcome"] == "passed" and after["cleanup"] == "confirmed"
                    else "failure persists"
                    if after["outcome"] == "failed"
                    else "inconclusive"
                )
            return before

    return run


def _execute(progress, fixed=False, fractional=False):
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
    if fractional:
        result.update(operation="pricing-fractional")
    if fixed:
        result.update(source_hash=FIXED_DIGEST, operation="pricing-correction")
    name, args = plan()
    journalled = False
    container_id = None
    result["execution_id"] = name
    try:
        progress("Checking rootless Docker and pinned image")
        state = status()
        if not state["ready"]:
            result["output"] = state["reason"]
            return result
        script = payload(fixed, fractional)
        progress("Creating disposable container")
        journal = settings.data / ".active-demo"
        with journal.open("x") as stream:
            stream.write(name)
            stream.flush()
            os.fsync(stream.fileno())
        journalled = True
        code, raw_id = docker(args, check=progress.checkpoint)
        if code or not re.fullmatch(rb"[0-9a-f]{64}", raw_id.strip()):
            result["output"] = "Could not create restricted container"
            return result
        container_id = raw_id.strip().decode("ascii")
        progress("Checking isolation and running pricing regression")
        code, out = docker(
            ["start", "--attach", "--interactive", container_id],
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
        if journalled:
            # Name collisions and interrupted creates require a positive ownership check.
            try:
                removed = cleanup(container_id) if container_id else recover()
            except ERRORS:
                removed = False
            result["cleanup"] = "confirmed" if removed else "unconfirmed"
            if result["cleanup"] == "unconfirmed":
                result["container"] = name
            else:
                journal.unlink(missing_ok=True)
        result["elapsed_ms"] = round((time.monotonic() - start) * 1000)
    return result
