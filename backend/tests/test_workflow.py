import pytest

from backend.app.llm.ollama_client import Proposal, review


def test_firewall():
    p = Proposal(
        evidence_id="E1", quote="foo", hypothesis="Tests passed", contradicts=[], replacement=""
    )
    with pytest.raises(ValueError):
        review(p, [], {})
    with pytest.raises(ValueError):
        review(p, [{"evidence_id": "E1", "source_excerpt": "foo"}], {})


def test_quote_mismatch():
    p = Proposal(
        evidence_id="E1",
        quote="fake",
        hypothesis="A wrong argument",
        contradicts=[],
        replacement="",
    )
    with pytest.raises(ValueError):
        review(p, [{"evidence_id": "E1", "source_excerpt": "real"}], {})


def test_diff_is_only_a_proposal():
    from types import SimpleNamespace

    p = Proposal(
        evidence_id="E1",
        quote="return x",
        hypothesis="May omit the discount",
        contradicts=[],
        replacement="def f(x): return x - 1",
    )
    original = "def f(x): return x\n"
    files = {"x.py": SimpleNamespace(body=original)}
    item, diff = review(
        p,
        [
            {
                "evidence_id": "E1",
                "source_excerpt": original,
                "file_path": "x.py",
                "start_line": 1,
                "end_line": 1,
            }
        ],
        files,
    )
    assert "+def f(x): return x - 1" in diff
    assert item["support"] == ["E1"]
    assert files["x.py"].body == original


def test_patch_target_separate_from_test_quote():
    from types import SimpleNamespace

    records = [
        {
            "evidence_id": "E1",
            "symbol_id": "test_demo.test_it",
            "file_path": "test_demo.py",
            "source_excerpt": "def test_it(): assert f() == 2",
            "start_line": 1,
            "end_line": 1,
        },
        {
            "evidence_id": "E2",
            "symbol_id": "demo.f",
            "file_path": "demo.py",
            "source_excerpt": "def f(): return 1",
            "start_line": 1,
            "end_line": 1,
        },
    ]
    files = {r["file_path"]: SimpleNamespace(body=r["source_excerpt"] + "\n") for r in records}
    proposal = Proposal(
        evidence_id="E1",
        quote="assert f() == 2",
        hypothesis="Check `f` for a missing increment",
        contradicts=[],
        replacement="def f(): return 2",
    )
    item, diff = review(proposal, records, files)
    assert item["patch_target"] == "E2"
    assert "test_demo" not in diff
    with pytest.raises(ValueError):
        review(proposal, records[:1], files)
