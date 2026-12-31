import os
import re
import stat
from pathlib import Path

from pathspec import GitIgnoreSpec

from ..core.config import settings
from ..core.security import approved_directory, redact, valid_path
from .git_loader import git

SKIP = {
    ".git",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "build",
    "dist",
    "vendor",
    "__pycache__",
    "site-packages",
    ".tox",
    "target",
    "generated",
    "migrations",
}
SECRET = re.compile(
    r"credential|secret|private[_-]?key|password|\.env|token\.py|_pb2\.py", re.IGNORECASE
)


def safe(name):
    return not (
        name.startswith((".", "-"))
        and name != ".gitignore"
        or name.lower() in SKIP
        or SECRET.search(name)
        or "/" in name
        or "\\" in name
    )


def scan(root, remote, head, check):
    limits = settings
    total = count = 0
    rules = {}
    files = {}

    def entries():
        if remote:
            for row in git(root, "ls-tree", "-rlz", head).split(b"\0"):
                if not row:
                    continue
                meta, name = row.split(b"\t", 1)
                mode, _, oid, size = meta.split()
                if mode in (b"100644", b"100755") and valid_path(name.decode()):
                    yield Path(name.decode()), int(size), oid.decode(), None
        else:
            root_dir = approved_directory(root)
            for folder, dirs, names, fd in os.fwalk(root_dir, follow_symlinks=False):
                dirs[:] = [d for d in dirs if safe(d)] if "pyvenv.cfg" not in names else []
                if "pyvenv.cfg" in names:
                    continue
                for name in sorted(names):
                    path = Path(folder) / name
                    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    if stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                        yield path.relative_to(root_dir), info.st_size, None, fd

    for i, (path, size, oid, fd) in enumerate(entries()):
        if i > limits.max_files * 20:
            raise ValueError("Too many entries")
        if not valid_path(str(path)) or redact(str(path)) != str(path):
            continue
        if not all(map(safe, path.parts)) or size > limits.max_file:
            continue
        if path.name != ".gitignore" and path.suffix != ".py":
            continue
        if any(p in rules and rules[p].match_file(str(path.relative_to(p))) for p in path.parents):
            continue
        total += size
        count += 1
        if count > limits.max_files or total > limits.max_bytes:
            raise ValueError("Repository exceeds indexing limits")
        if count % 25 == 0:
            check(f"Scanning file {count}")
        if oid:
            raw = git(root, "cat-file", "blob", oid)
        else:
            with os.fdopen(
                os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb"
            ) as stream:
                opened = os.fstat(stream.fileno())
                if (
                    not stat.S_ISREG(opened.st_mode)
                    or opened.st_nlink != 1
                    or opened.st_size != size
                ):
                    continue
                raw = stream.read(limits.max_file + 1)
        if b"\0" in raw or len(raw) > limits.max_file:
            continue
        try:
            body = raw.decode("utf8")
        except UnicodeDecodeError:
            continue
        if path.name == ".gitignore":
            rules[path.parent] = GitIgnoreSpec.from_lines(body.splitlines())
        elif (
            body.strip()
            and redact(body) == body
            and not re.search(
                r"-----BEGIN .*PRIVATE KEY-----|(?i:password|api_key|access_token)\s*=\s*['\"]",
                body,
            )
        ):
            files[str(path)] = body
    if not files:
        raise ValueError("No eligible Python files")
    return files
