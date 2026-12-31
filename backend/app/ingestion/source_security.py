"""Classify Python literals without executing source. Only sanitized text leaves ingestion."""

import ast
import io
import re
import tokenize
import warnings

from ..core.security import PATTERNS, redact

POLICY_VERSION = 3
MARKER = "[REDACTED]"
_FIELD = re.compile(
    r"(?:^|_)(?:password|passwd|pwd|api_?key|secret|secret_?key|token|authorization|private_?key|access_?key)$",
    re.IGNORECASE,
)


def sensitive_name(target):
    if isinstance(target, ast.Attribute):
        target = target.attr
    if isinstance(target, ast.Name):
        target = target.id
    if isinstance(target, ast.Subscript):
        target = target.slice
    if isinstance(target, ast.Constant):
        target = target.value
    if not isinstance(target, str):
        return False
    name = re.sub(r"([a-z])([A-Z])", r"\1_\2", target).replace("-", "_")
    return bool(_FIELD.search(name))


def literal_values(target, value):
    """Select value expressions. Lookup keys and function names are not credential values."""
    if isinstance(target, (ast.Tuple, ast.List)) and isinstance(value, (ast.Tuple, ast.List)):
        for key, item in zip(target.elts, value.elts, strict=False):
            yield from literal_values(key, item)
    elif sensitive_name(target) and value is not None:
        if isinstance(value, (ast.Constant, ast.JoinedStr)):
            if not isinstance(value, ast.Constant) or value.value not in (None, False, "", b""):
                yield value
        elif isinstance(value, (ast.BinOp, ast.BoolOp, ast.IfExp)):
            for child in ast.iter_child_nodes(value):
                yield from literal_values(target, child)
        elif isinstance(value, (ast.List, ast.Tuple, ast.Set)):
            for item in value.elts:
                yield from literal_values(target, item)
        elif isinstance(value, ast.Dict):
            for item in value.values:
                yield from literal_values(target, item)
        elif isinstance(value, ast.Call):
            method = getattr(value.func, "attr", getattr(value.func, "id", ""))
            if method in {"get", "getenv", "setdefault"} and len(value.args) > 1:
                yield from literal_values(target, value.args[1])
            if isinstance(value.func, ast.Attribute) and isinstance(value.func.value, ast.Constant):
                yield from literal_values(target, value.func.value)


def credential_nodes(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                yield from literal_values(target, node.value)
        elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
            yield from literal_values(node.target, node.value)
        elif isinstance(node, ast.Call) and len(node.args) >= 2:
            method = getattr(node.func, "attr", getattr(node.func, "id", ""))
            if method in {"get", "getenv", "setdefault"}:
                yield from literal_values(node.args[0], node.args[1])
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                yield from literal_values(key, value)
        elif isinstance(node, ast.keyword):
            yield from literal_values(node.arg, node.value)
        elif isinstance(node, ast.arguments):
            args = node.posonlyargs + node.args
            for arg, default in zip(reversed(args), reversed(node.defaults), strict=False):
                yield from literal_values(arg.arg, default)
            for arg, default in zip(node.kwonlyargs, node.kw_defaults, strict=True):
                yield from literal_values(arg.arg, default)
        elif isinstance(node, ast.Constant) and isinstance(node.value, (bytes, str)):
            text = (
                node.value if isinstance(node.value, str) else node.value.decode(errors="replace")
            )
            if redact(text) != text:
                yield node


def sanitize_source(body, *, exclude_isolated=False):
    """Return safe Python with physical lines preserved, or None when unsafe to represent."""
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    if re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----", body, re.IGNORECASE):
        return None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(body)
    except (SyntaxError, ValueError, RecursionError):
        # Keep harmless syntax errors available for Ruff. Never guess credential boundaries.
        return body if redact(body) == body and not _FIELD_HINT.search(body) else None

    raw = body.encode()
    lines = raw.split(b"\n")
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line) + 1)
    edits = {}
    for node in credential_nodes(tree):
        begin = offsets[node.lineno - 1] + node.col_offset
        end = offsets[node.end_lineno - 1] + node.end_col_offset
        breaks = node.end_lineno - node.lineno
        edits[begin, end] = (
            b'"""[REDACTED]' + b"\n" * breaks + b'"""' if breaks else b'"[REDACTED]"'
        )
    try:
        for tok in tokenize.generate_tokens(io.StringIO(body).readline):
            if tok.type == tokenize.COMMENT and redact(tok.string) != tok.string:
                if tok.string.count('"""') % 2 or tok.string.count("'" * 3) % 2:
                    return None
                end = offsets[tok.start[0] - 1] + len(lines[tok.start[0] - 1])
                edits[end - len(tok.string.encode()), end] = b"# [REDACTED]"
    except (tokenize.TokenError, IndentationError):
        return None
    # Replace outer expressions first. AST offsets count UTF-8 bytes, unlike tokenizer columns.
    parts = []
    cursor = 0
    for (begin, end), replacement in sorted(
        edits.items(), key=lambda item: (item[0][0], -item[0][1])
    ):
        if begin < cursor:
            continue
        parts.extend((raw[cursor:begin], replacement))
        cursor = end
    result = b"".join([*parts, raw[cursor:]]).decode()
    if PATTERNS.search(result):
        return None
    if edits:
        if exclude_isolated and len(tree.body) == 1:
            stmt = tree.body[0]
            if (
                isinstance(stmt, (ast.Assign, ast.AnnAssign))
                and isinstance(stmt.value, (ast.Constant, ast.JoinedStr))
                and any(credential_nodes(stmt))
            ):
                return None
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                ast.parse(result)
        except (SyntaxError, ValueError, RecursionError):
            return None
    return result


_FIELD_HINT = re.compile(
    r"(?i)password|passwd|pwd|secret|api[_-]?key|token|authorization|private[_-]?key"
)
