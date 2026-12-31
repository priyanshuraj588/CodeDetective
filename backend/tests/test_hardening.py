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
