from backend.app.analysis.ast_parser import parse
from backend.app.analysis.dependency_graph import impact, resolve


def test_recursive():
    nodes, edges = resolve(
        [
            parse("a.py", "def f(): f()"),
            parse("test_x.py", "from a import f as g\ndef test_it(): g()"),
        ]
    )
    assert impact(nodes, edges, "a.f", 2, [])["tests"][0]["path"] == "test_x.py"


def test_invalid():
    assert parse("x.py", "def broken")["error"]


def test_coverage(tmp_path, monkeypatch):
    from backend.app.analysis.coverage_map import coverage_links
    from backend.app.core.config import settings

    file = tmp_path / "coverage.json"
    file.write_text(
        '{"commit_hash":"abc","files":{"a.py":{"contexts":{"2":["test_a.py::test_1|run"]}}}}'
    )
    monkeypatch.setattr(settings, "coverage", {"demo": file})
    assert not coverage_links("demo", "other", ["a.py", "test_a.py"])
    assert coverage_links("demo", "abc", ["a.py", "test_a.py"]) == {"a.py": {2: ["test_a.py"]}}


def test_parser_complexity():
    import pytest

    from backend.app.analysis.ast_parser import parse
    from backend.app.analysis.worker import isolate

    for parser in (parse, lambda path, body: isolate("parse", path, body)):
        with pytest.raises(ValueError):
            parser("x.py", "a+" * 160 + "a")
