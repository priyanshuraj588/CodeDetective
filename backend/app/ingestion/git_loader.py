import os
import re
import shutil
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path

from ..core.config import settings


def git(path, *args):
    env = {
        "PATH": os.defpath,
        "HOME": "/nonexistent",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_ALLOW_PROTOCOL": "https",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_LITERAL_PATHSPECS": "1",
    }
    return subprocess.run(
        [
            "/usr/bin/git",
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "http.followRedirects=false",
            *args,
        ],
        cwd=path,
        env=env,
        check=True,
        capture_output=True,
        timeout=60,
    ).stdout


def location(source, refresh=False):
    if re.fullmatch(
        r"https://github\.com/[\w-]+/[\w.-]+", source, re.ASCII
    ) and not source.endswith(("/.", "/..")):
        root = settings.data / "repositories"
        dest = root / sha256(source.encode()).hexdigest()
        if refresh:
            root.mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                git(
                    ".",
                    "clone",
                    "--bare",
                    "--depth=50",
                    "--single-branch",
                    "--no-tags",
                    "--",
                    source,
                    str(Path(tmp).absolute() / "repo"),
                )
                if dest.exists():
                    shutil.rmtree(dest)
                (Path(tmp) / "repo").rename(dest)
        return dest, True
    for p in settings.approved:
        if source == str(p) and p.is_dir() and not p.is_symlink():
            return p.resolve(), False
    raise ValueError("Use an approved folder or https://github.com/owner/repo")


def history(path, head):
    if not head:
        return []
    data = git(
        path,
        "log",
        "--no-ext-diff",
        "--no-textconv",
        "-30",
        "--format=%x1e%H%x09%as%x09%s",
        "--name-only",
        head,
    ).decode(errors="replace")
    result = []
    for entry in data.split("\x1e"):
        if not entry.strip():
            continue
        title, *files = entry.strip().splitlines()
        parts = title.split("\t", 2)
        if len(parts) == 3 and re.fullmatch("[a-f0-9]{40,64}", parts[0]):
            result.append(
                {
                    "hash": parts[0],
                    "date": parts[1],
                    "message": parts[2][:200],
                    "files": [x for x in files if x.endswith(".py")][:500],
                }
            )
    return result
