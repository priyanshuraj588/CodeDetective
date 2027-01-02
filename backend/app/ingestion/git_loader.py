import os
import re
import shutil
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path

from ..core.config import settings
from ..core.process import bounded
from ..core.security import approved_directory, github, redact, valid_path


def validate_git(args):
    oid = r"(?:[a-f0-9]{40}|[a-f0-9]{64})"
    match args:
        case ("clone", "--bare", "--depth=50", "--single-branch", "--no-tags", "--", source, dest):
            github(source)
            return Path(dest).is_absolute()
        case ("rev-list", "--first-parent", "--max-count=51", sha):
            return re.fullmatch(oid, sha)
        case ("rev-parse", "--verify", "HEAD^{commit}"):
            return True
        case (
            "log",
            "--no-ext-diff",
            "--no-textconv",
            "-30",
            "--format=%x1e%H%x09%as%x09%s",
            "--name-only",
            sha,
        ) | ("ls-tree", "-rlz", sha):
            return re.fullmatch(oid, sha)
        case ("show", "--no-ext-diff", "--no-textconv", "--format=", sha, "--", name) | (
            "blame",
            "--no-textconv",
            "-s",
            sha,
            "--",
            name,
        ):
            return re.fullmatch(oid, sha) and valid_path(name)
        case ("cat-file", ("blob" | "-s"), spec):
            sha, colon, name = spec.partition(":")
            return re.fullmatch(oid + r"\^?", sha) and (not colon or valid_path(name))
    return False


def git(path, *args, check=None):
    if not validate_git(args):
        raise ValueError("Disallowed Git operation")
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
    code, output = bounded(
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
        limit=8_000_000,
        timeout=60,
        check=check,
    )
    if code:
        raise subprocess.CalledProcessError(code, "git")
    return output


def location(source, refresh=False, checkpoint=None):
    if source.startswith("https://"):
        github(source)
        root = settings.data / "repositories"
        dest = root / sha256(source.encode()).hexdigest()
        if root.is_symlink() or dest.is_symlink():
            raise ValueError("Invalid managed directory")
        if refresh:
            root.mkdir(exist_ok=True)
            used = sum(p.lstat().st_size for p in root.rglob("*"))
            if (
                shutil.disk_usage(root).free < settings.disk_reserve
                or used >= settings.clone_budget
            ):
                raise ValueError("Repository storage budget")
            with tempfile.TemporaryDirectory(dir=root) as tmp:

                def monitor():
                    if checkpoint:
                        checkpoint()
                    try:
                        size = sum(p.lstat().st_size for p in Path(tmp).rglob("*"))
                    except FileNotFoundError:
                        return  # Git renames temporary packs while receiving.
                    if (
                        size > settings.max_clone_bytes
                        or used + size > settings.clone_budget
                        or shutil.disk_usage(root).free < settings.disk_reserve
                    ):
                        raise ValueError("Clone limit exceeded")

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
                    check=monitor,
                )
                monitor()
                if dest.exists():
                    shutil.rmtree(dest)
                (Path(tmp) / "repo").rename(dest)
        return dest, True
    for p in settings.approved:
        if source == str(p) and p.is_dir() and not p.is_symlink():
            return approved_directory(p), False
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
                    "message": redact(parts[2])[:200],
                    "files": [
                        x for x in files if x.endswith(".py") and valid_path(x) and redact(x) == x
                    ][:500],
                }
            )
    return result
