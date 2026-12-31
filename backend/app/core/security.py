"""Shared validation for untrusted text, repository addresses and path components."""

import re
from pathlib import Path

GITHUB = re.compile(r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100})")
PATTERNS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"
    r"|(?:gh[pousr]_|github_pat_|sk-|AKIA|ASIA|xox[baprs]-|AIza)[a-zA-Z0-9_-]{12,}"
    r"|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}"
    r"|https?://[^/\s@]+@"
    r"|\bBearer\s+[^\s,;]+",
    re.IGNORECASE | re.DOTALL,
)
SECRETS = re.compile(
    PATTERNS.pattern
    + r"""|\b(?:[\w-]*[_-])?(?:password|passwd|pwd|api[_-]?key|secret|secret[_-]?key|private[_-]?key|(?:access[_-]?|refresh[_-]?)?token|authorization)\b['"]?\s*[:=]\s*(?:["']{3}.*?(?:["']{3}|\Z)|['"][^'"\n]*['"]|[^\n,;]+)""",
    re.IGNORECASE | re.DOTALL,
)


def redact(value):
    if isinstance(value, str):
        return SECRETS.sub("[REDACTED]", value)
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, dict):
        return {
            redact(key): "[REDACTED]" if SECRETS.match(f"{key}=value") else redact(item)
            for key, item in value.items()
        }
    return value


def github(url):
    match = GITHUB.fullmatch(url)
    if not match or match[2] in {".", ".."} or match[2].endswith("."):
        raise ValueError("Invalid GitHub URL")
    return match.groups()


def valid_path(path):
    return bool(
        path
        and len(path) <= 1024
        and not path.startswith(("/", "-"))
        and "\\" not in path
        and not any(ord(c) < 32 or ord(c) == 127 for c in path)
        and all(x not in ("", ".", "..") for x in path.split("/"))
    )


def approved_directory(path):
    root = Path(path).absolute()
    if ".." in root.parts or root == root.parent or root.resolve() != root or not root.is_dir():
        raise ValueError("Invalid approved directory")
    return root
