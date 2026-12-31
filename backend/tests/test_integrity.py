from hashlib import sha256
from types import SimpleNamespace

import pytest

from backend.app.evidence.integrity import project_report
from backend.app.evidence.validator import verify


def checksum(value):
    return sha256(value.encode("utf-8")).hexdigest()


def archive(raw, **overrides):
    report = {"repository_id": 1, "commit_hash": "a" * 40}
    item = dict(
        report,
        evidence_id="E1",
        file_path="parser.py",
        symbol_id="parser",
        start_line=1,
        end_line=len(raw.splitlines()),
        source_excerpt=raw,
        content_hash=checksum(raw),
        verification_status="verified source",
    )
    item.update(overrides)
    return dict(report, records=[item])


def project(report, fresh=False):
    result = project_report(report, fresh=fresh)
    assert project_report(result) == result
    item = result["records"][0]
    assert (
        item["displayed_content_hash"] == item["content_hash"] == checksum(item["source_excerpt"])
    )
    return item


def test_original_and_displayed():
    raw = "def café(): return 1"
    record = project(archive(raw), fresh=True)
    assert record["verification_status"] == "verified source"
    assert record["original_content_hash"] == checksum(raw)
    assert not record["redacted"]
    assert project(archive(raw))["original_verification_status"] == "recorded"


@pytest.mark.parametrize("fresh", [True, False])
def test_redaction_retains_provenance_only(fresh):
    raw = 'password = "fixtureOnly"\napi_key = """fixtureOnly\nfixtureOnly"""\nprint(1)'
    item = project(archive(raw), fresh=fresh)
    assert item["original_verification_status"] == ("verified" if fresh else "recorded")
    assert item["displayed_verification_status"] == item["verification_status"] == "redacted"
    assert item["redacted"] and item["source_excerpt"].count("[REDACTED]") == 2
    assert item["original_content_hash"] is None
    for forbidden in ("fixtureOnly", checksum(raw), checksum("fixtureOnly")):
        assert forbidden not in str(item)


@pytest.mark.parametrize(
    "change,status",
    [
        ({"content_hash": None}, "unverified"),
        ({"verification_status": None}, "unverified"),
        ({"verification_status": "failed"}, "failed"),
        ({"start_line": 0}, "unverified"),
        ({"commit_hash": "b" * 40}, "unverified"),
        ({"content_hash": "0" * 64}, "failed"),
    ],
)
def test_old_or_failed_metadata(change, status):
    item = project(archive("password=fixtureOnly", **change))
    assert item["original_verification_status"] == status
    assert item["original_content_hash"] is None
    assert "fixtureOnly" not in str(item)


def test_stale_hash_and_source_failure():
    raw = "x = 42"
    report = archive(raw)
    item = report["records"][0]
    nodes = {"parser": {"path": "parser.py", "start": 1, "end": 1}}
    files = {"parser.py": SimpleNamespace(body=raw, digest=checksum(raw))}
    repo = SimpleNamespace(id=1, head=report["commit_hash"])
    assert verify(item, repo, nodes, files)
    files["parser.py"].body = "x = 43"
    assert not verify(item, repo, nodes, files)
    stored = project_report(report, fresh=True)
    stored["records"][0]["displayed_content_hash"] = "0" * 64
    assert project(stored)["verification_status"] == "failed"
    item["source_excerpt"] = "[REDACTED]"
    assert project(report)["original_verification_status"] == "failed"


def test_recheck_indexed_credentials_without_hash_disclosure():
    from backend.app.ingestion.source_security import POLICY_VERSION

    raw = 'password = "fixtureOnly"'
    item = project(archive(raw, source_policy=POLICY_VERSION), fresh=True)
    assert item["original_verification_status"] == "verified"
    assert item["redacted"] and "fixtureOnly" not in str(item)
    assert checksum(raw) not in str(item)


def test_legacy_nested_values_and_incomplete_fragment():
    report = archive('def parse_token(password="fixtureOnly"): pass')
    report["test_outputs"] = [{"password": "fixtureOnly"}]
    assert "fixtureOnly" not in str(project_report(report))
    assert project(report)["redacted"]


def test_reject_cross_revision_and_out_of_range_quotes():
    raw = "def line(): pass"
    data = archive(raw)
    citation = data["records"][0]
    node = {"parser": {"path": "parser.py", "start": 1, "end": 1}}
    files = {"parser.py": SimpleNamespace(body=raw, digest=checksum(raw))}
    repo = SimpleNamespace(id=1, head=data["commit_hash"])
    for change in ({"repository_id": 2}, {"commit_hash": "x"}, {"end_line": 2}, {"start_line": 0}):
        assert not verify({**citation, **change}, repo, node, files)
    for field, value, state in (
        ("integrity_version", 88, "unverified"),
        ("displayed_content_hash", None, "unverified"),
        ("original_content_hash", "a" * 64, "failed"),
        ("original_verification_status", "invalid", "unverified"),
    ):
        stored = project_report(data, fresh=True)
        stored["records"][0][field] = value
        assert project_report(stored)["records"][0]["original_verification_status"] == state
