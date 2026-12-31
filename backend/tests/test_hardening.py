from pathlib import Path
from threading import Event

import pytest

from backend.app.core.config import settings
from backend.app.core.process import bounded
from backend.app.core.security import redact, valid_path
from backend.app.ingestion import git_loader
from backend.app.ingestion.file_scanner import scan
from backend.app.services import job_manager


@pytest.mark.parametrize(
    "path", ["../file.py", "x/../a.py", "/root/a.py", "--config", "x\\f.py", "a\n.py", "./x.py"]
)
def test_paths(path):
    assert not valid_path(path)
    with pytest.raises(ValueError):
        git_loader.git(".", "blame", "--no-textconv", "-s", "f" * 40, "--", path)


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com@localhost/u/r",
        "https://github.com/u/r%2f..",
        "https://github.com/u/r#ref",
        "https://github.com/a/..",
        "https://github.com/u/r.git?x",
        "https://github.com:443/o/r",
        "file:///tmp/demo",
    ],
)
def test_remote(url):
    with pytest.raises(ValueError):
        git_loader.location(url)


def test_clone_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data", tmp_path)
    monkeypatch.setattr(settings, "max_clone_bytes", 4)

    def fake(*args, check):
        dest = Path(args[-1])
        dest.mkdir()
        (dest / "pack").write_bytes(b"large")
        check()

    monkeypatch.setattr(git_loader, "git", fake)
    with pytest.raises(ValueError, match="Clone limit"):
        git_loader.location("https://github.com/a/repo", True)
    assert not list((tmp_path / "repositories").iterdir())


def test_symlinks_and_limits(tmp_path, monkeypatch):
    real = tmp_path / "safe"
    real.mkdir()
    (real / "a.py").write_text("x = 1")
    (tmp_path / "link").symlink_to(real)
    alias = tmp_path / "link" / "child"
    (real / "child").mkdir()
    monkeypatch.setattr(settings, "approved", [alias])
    with pytest.raises(ValueError):
        git_loader.location(str(alias))
    (real / "private.py").write_text('API_KEY = "not-for-export"')
    (real / "hop").symlink_to(tmp_path)
    assert scan(real, False, None, print) == {"a.py": "x = 1"}
    monkeypatch.setattr(settings, "max_bytes", 2)
    with pytest.raises(ValueError):
        scan(real, False, None, print)


def test_redact():
    values = [
        "Bearer synthetic-value",
        "token=synthetic-value",
        '{"password":"synthetic-value"}',
        "https://user:synthetic-value@example.org",
        "-----BEGIN PRIVATE KEY-----\nsynthetic-value\n-----END PRIVATE KEY-----",
    ]
    assert "synthetic-value" not in str(redact({"data": values}))


def test_bounded_process():
    with pytest.raises(ValueError):
        bounded(["echo", "hello"], env={})
    with pytest.raises(OverflowError) as error:
        bounded(["/usr/bin/printf", "abcdef"], env={}, limit=3)
    assert error.value.args == (b"abc",)
    with pytest.raises(TimeoutError):
        bounded(["/usr/bin/sleep", "2"], env={}, timeout=0.05)

    def cancel():
        raise InterruptedError

    with pytest.raises(InterruptedError):
        bounded(["/usr/bin/sleep", "2"], env={}, check=cancel)
    with pytest.raises(ValueError):
        git_loader.git(".", "show", "--help")
    with pytest.raises(ValueError):
        git_loader.git(".", "cat-file", "blob", "--filters")


def test_queue_limit(monkeypatch):
    monkeypatch.setattr(job_manager, "pending", {i: Event() for i in range(8)})
    with pytest.raises(ValueError):
        job_manager.submit("index", None)
    assert job_manager.request_cancel(1)
    assert job_manager.pending[1].is_set()
    assert not job_manager.request_cancel(99)


def test_http_limits(monkeypatch):
    import httpx

    from backend.app.core.http import read_json

    original = httpx.Client
    calls = []
    responses = iter(
        [
            httpx.Response(302, headers={"location": "http://localhost/"}),
            httpx.Response(200, content=b"x" * 512001),
            httpx.Response(200, json=[]),
            httpx.Response(200, json={"ok": True}),
        ]
    )

    def handler(request):
        calls.append(request)
        return next(responses)

    monkeypatch.setattr(
        httpx, "Client", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs)
    )
    url = "https://api.github.com/repos/example/project/issues/1"
    with pytest.raises(httpx.HTTPStatusError):
        read_json(url, timeout=2)
    assert len(calls) == 1
    with pytest.raises(ValueError, match="limits"):
        read_json(url, timeout=2)
    with pytest.raises(TypeError, match="JSON object"):
        read_json(url, timeout=2)
    assert read_json(url, timeout=2) == {"ok": True}


def test_binary_and_venv_exclusion(tmp_path):
    v = tmp_path / "nested"
    v.mkdir()
    (v / "pyvenv.cfg").touch()
    (v / "ignored.py").write_text("pass")
    (tmp_path / "binary.py").write_bytes(b"\x00abc")
    (tmp_path / "encoded.py").write_bytes(b"\xff")
    (tmp_path / "nested.txt").write_text("plain")
    with pytest.raises(ValueError, match="No eligible"):
        scan(tmp_path, False, None, print)


def test_ollama_malformed(monkeypatch):
    from backend.app.llm import ollama_client

    monkeypatch.setattr(ollama_client, "read_json", lambda *a, **kw: {"models": None})
    assert not ollama_client.available()
    with pytest.raises(ValueError, match="quotable"):
        ollama_client.generate("trace", [{"source_excerpt": "password=example"}])


def test_clone_cancellation_preserves_previous_snapshot(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data", tmp_path)
    url = "https://github.com/example/demo"
    target, _ = git_loader.location(url)
    target.mkdir(parents=True)
    marker = target / "previous"
    marker.write_bytes(b"preserved")

    def interrupt():
        raise InterruptedError

    def clone(*args, check):
        Path(args[-1]).mkdir()
        check()

    monkeypatch.setattr(git_loader, "git", clone)
    with pytest.raises(InterruptedError):
        git_loader.location(url, True, interrupt)
    assert list(target.parent.iterdir()) == [target]
    assert marker.read_bytes() == b"preserved"


def test_replace_file_with_symlink_before_open(tmp_path, monkeypatch):
    import os

    root = tmp_path / "root"
    root.mkdir()
    path = root / "original.py"
    path.write_text("original")
    outside = tmp_path / "outside.py"
    outside.write_text("sensitive")
    real_open = os.open

    def swap(name, flags, *args, **kwargs):
        if name == path.name:
            path.rename(root / "old")
            path.symlink_to(outside)
        return real_open(name, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", swap)
    with pytest.raises(OSError):
        scan(root, False, None, print)
    assert path.is_symlink()


def test_storage_reserve_denies_before_transfer(tmp_path, monkeypatch):
    from backend.app.ingestion.indexer import index

    monkeypatch.setattr(settings, "data", tmp_path)
    monkeypatch.setattr(settings, "disk_reserve", 2**62)
    monkeypatch.setattr(git_loader, "git", lambda *a, **kw: pytest.fail("unexpected Git call"))
    with pytest.raises(ValueError, match="storage budget"):
        git_loader.location("https://github.com/a/repo", True)
    with pytest.raises(ValueError, match="Low disk space"):
        index("missing", print)
