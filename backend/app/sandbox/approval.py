"""A one-time approval for the only supported operation. No token retrieval API."""

import fcntl
import hashlib
import os
import secrets
import time
from contextlib import contextmanager
from tempfile import NamedTemporaryFile

from ..core.config import settings

OPERATION = "pricing-regression"
TTL = 120


def _directory():
    path = settings.data / ".approvals"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
        raise PermissionError("Private approval directory required")
    return path


def _digest(code):
    return hashlib.sha256((OPERATION + ":" + code).encode()).hexdigest()


@contextmanager
def exclusive(name):
    with (_directory() / name).open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def issue():
    if not settings.sandbox_enabled:
        raise PermissionError("Sandbox is disabled")
    code = secrets.token_urlsafe(24)
    folder = _directory()
    with NamedTemporaryFile(mode="w", dir=folder, delete=False) as f:
        f.write(_digest(code))
    with exclusive("issue.lock"):
        os.replace(f.name, folder / "current")
    return code


def consume(code):
    if not settings.sandbox_enabled:
        return False
    try:
        with exclusive("issue.lock"):
            path = _directory() / "current"
            if path.is_symlink() or not 0 <= time.time() - path.stat().st_mtime < TTL:
                return False
            if not secrets.compare_digest(path.read_text(), _digest(code)):
                return False
            path.unlink()
            return True
    except (OSError, UnicodeError):
        return False


if __name__ == "__main__":
    if not settings.sandbox_enabled:
        raise SystemExit("Enable CD_SANDBOX_ENABLED in .env first.")
    print("One pricing regression in rootless Docker. Expires in 120 seconds.")
    print(issue())
