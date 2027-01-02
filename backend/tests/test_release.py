"""Offline regression checks for the release workflow."""

import sys
from types import SimpleNamespace

import pytest

from backend.app.analysis import git_analyzer
from backend.app.analysis.ast_parser import parse
from backend.app.analysis.dependency_graph import impact, resolve
from backend.app.core.config import settings
from backend.app.ingestion.file_scanner import scan
from backend.app.ingestion.source_security import sanitize_source
from backend.app.retrieval import vectors
from backend.app.sandbox import approval


def test_dispatch_alias_route_and_test_ranking():
    nodes, edges = resolve(
        [
            parse("base.py", "class Service: pass"),
            parse(
                "app.py",
                """import base as core
from base import missing
class Store(core.Service):
    def load(self): return 1
    def view(self): return self.load()
    def view(self): return 2
@api.get("/status")
def status(): return Store()
""",
            ),
        ]
    )
    assert "app.Store.view@6" in nodes
    assert all(
        any(e["source"] == a and e["target"] == b and e["resolved"] for e in edges)
        for a, b in [
            ("app.Store", "base.Service"),
            ("app.Store.view", "app.Store.load"),
            ("app", "base"),
        ]
    )
    nodes["app.Store"]["covered_by"] = ["test_view.py"]
    result = impact(
        nodes, edges, "app.Store", 4, [{"files": ["app.py", "test_view.py"], "hash": "a" * 40}]
    )
    assert result["endpoints"] == ["GET /status"]
    assert result["tests"][0]["score"] == 6
    with pytest.raises(ValueError, match="Unknown"):
        impact(nodes, edges, "missing", 4, [])


@pytest.mark.parametrize(
    "assignment",
    [
        "apiKey = 'fixtureValue' if enabled else 'fixtureValue'",
        "config.password = ['fixtureValue', 'fixtureValue']",
        "token = env.get('NAME','fixtureValue')",
        "user, secret = 'a','fixtureValue'",
        "secret = 'fixtureValue'.strip()",
        "secret = f'fixtureValue{value}'",
        "data = 2 # password=fixtureValue",
        "password = {'name':'fixtureValue'}",
    ],
)
def test_nested_values_preserve_safe_lines(assignment):
    cleaned = sanitize_source(assignment + "\ncount = 4\n")
    assert cleaned.endswith("count = 4\n")
    assert "fixtureValue" not in cleaned and "[REDACTED]" in cleaned


def test_unsafe_content_skipped(tmp_path):
    for i, value in enumerate(
        [
            "-----BEGIN PRIVATE KEY-----",
            '# password = """fixtureValue',
            'token="fixtureValue"',
            "",
            "\0",
        ]
    ):
        (tmp_path / f"bad{i}.py").write_text(value)
    (tmp_path / "valid.py").write_text("def ok(): return True")
    notes = []
    assert list(scan(tmp_path, False, None, print, notes)) == ["valid.py"]
    assert len(notes) == 5 and "fixtureValue" not in str(notes)


def test_history_unavailable_blobs(monkeypatch):
    from subprocess import CalledProcessError

    def fetch(*args):
        if args[-1].endswith(":old.py"):
            raise CalledProcessError(1, "git")
        if args[-2] == "-s":
            return b"99999999" if args[-1].endswith(":big.py") else b"1"
        return b"\xff"

    monkeypatch.setattr(git_analyzer, "git", fetch)
    assert git_analyzer._snapshot(".", "a" * 40, "old.py") == ""
    for path in ("big.py", "binary.py"):
        assert git_analyzer._snapshot(".", "a" * 40, path) is None
    assert git_analyzer._definitions("def bad(", "bad.py") is None


def test_encoder_policy_and_changed_weights(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "embeddings", tmp_path)
    with pytest.raises(ValueError, match="safetensors"):
        vectors.encoder(vectors.model_key())
    weights = tmp_path / "model.safetensors"
    weights.write_bytes(b"initial")
    opts = {}

    def factory(path, **kw):
        opts.update(kw)
        return object()

    monkeypatch.setitem(
        sys.modules, "sentence_transformers", SimpleNamespace(SentenceTransformer=factory)
    )
    key = vectors.model_key()
    original = vectors.encoder(key)
    assert vectors.encoder(vectors.model_key()) is original
    assert opts["device"] == "cpu" and opts["local_files_only"] and not opts["trust_remote_code"]
    weights.write_bytes(b"updated")
    assert vectors.encoder(vectors.model_key()) is not original
    (tmp_path / "link").symlink_to(weights)
    with pytest.raises(ValueError):
        vectors.model_key()


def test_rank_invalid_and_tied(monkeypatch):
    monkeypatch.setitem(sys.modules, "faiss", None)
    assert vectors.rank([], []) == []
    assert vectors.rank([[0, 1], [1, 0], [1, 0]], [1, 0]) == [1, 2, 0]
    for matrix in ([[float("nan")]], [[1, 2]], [[20.0]], [[0.0]]):
        with pytest.raises(ValueError):
            vectors.rank(matrix, [1])
    with vectors.lock, pytest.raises(ValueError, match="capacity"):
        vectors.retrieve("query", [("a", "b")])


def test_approval_directory_permissions(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data", tmp_path)
    monkeypatch.setattr(settings, "sandbox_enabled", True)
    (tmp_path / ".approvals").mkdir(mode=0o755)
    (tmp_path / ".approvals").chmod(0o755)
    with pytest.raises(PermissionError):
        approval.issue()
