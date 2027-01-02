import ast
import json
import os
import time
from unittest.mock import Mock

import pytest

from backend.app.core.config import settings
from backend.app.sandbox import approval, executor, policy

INFO = {
    "SecurityOptions": ["name=rootless", "name=seccomp,profile=builtin"],
    "CgroupDriver": "systemd",
    "CgroupVersion": "2",
    "CpuCfsQuota": True,
    "CpuCfsPeriod": True,
    "PidsLimit": True,
    "MemoryLimit": True,
    "SwapLimit": True,
    "ServerVersion": "mock",
}


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data", tmp_path)
    monkeypatch.setattr(settings, "sandbox_enabled", True)

    def engine(args, **kw):
        match args[0]:
            case "info":
                return 0, json.dumps(INFO).encode()
            case "image":
                return 0, json.dumps([policy.IMAGE]).encode()
            case "create":
                return 0, args[2].split("-")[-1].encode() * 2
            case "start":
                return 1, b"Policy verified: mock\ntoken=fake-value\nFAIL: pricing regression"
            case "rm":
                return 0, b"id"
        raise AssertionError(args)

    fake = Mock(side_effect=engine)
    monkeypatch.setattr(executor, "docker", fake)
    return fake


def test_plan():
    name, args = policy.plan()
    assert policy.plan()[0] != name
    assert {
        "--network=none",
        "--ipc=none",
        "--cap-drop=ALL",
        "--read-only",
        "--user=65532:65532",
        "--security-opt=no-new-privileges",
        "--memory=128m",
        "--memory-swap=128m",
        "--cpus=0.5",
        "--pids-limit=32",
        "--pull=never",
        "--rm",
        "--log-driver=none",
        "--cgroupns=private",
        "--tmpfs=/work:rw,noexec,nosuid,nodev,size=8m,mode=1777",
    } <= set(args)
    assert policy.IMAGE in args and "@sha256:" in policy.IMAGE
    assert not any(
        x.startswith(("--privileged", "--volume", "--mount", "--pid", "-v"))
        for x in args
        if not x.startswith("--pids-limit")
    )
    assert args[-5:] == ["/usr/local/bin/python", "-I", "-B", "-u", "-"]
    # Parse the exact stdin bytes without executing the demo on the test host.
    ast.parse(policy.payload())


def test_disabled(monkeypatch):
    monkeypatch.setattr(executor, "docker", Mock(return_value=(0, json.dumps(INFO))))
    assert not executor.status()["ready"]
    with pytest.raises(PermissionError):
        approval.issue()
    with pytest.raises(PermissionError):
        executor.authorize("unknown")


def test_unavailable_and_environment(monkeypatch):
    fake = Mock(side_effect=FileNotFoundError)
    monkeypatch.setattr(executor, "bounded", fake)
    assert executor.status()["docker"] is False
    assert set(fake.call_args.kwargs["env"]) == {"PATH", "HOME"}
    assert fake.call_args.args[0][2] == f"unix:///run/user/{os.getuid()}/docker.sock"


@pytest.mark.parametrize(
    "override",
    [
        {"CgroupVersion": "1"},
        {"PidsLimit": False},
        {"CpuCfsQuota": False},
        {"MemoryLimit": False},
        {"SecurityOptions": ["name=rootless"]},
        {"CgroupDriver": "none"},
    ],
)
def test_require_controls(sandbox, override):
    sandbox.side_effect = [(0, json.dumps(INFO | override))]
    assert not executor.status()["ready"]
    assert sandbox.call_count == 1


def test_integrity(sandbox, tmp_path, monkeypatch):
    sandbox.side_effect = [(0, json.dumps(INFO)), (0, b'["python:latest"]')]
    assert not executor.status()["ready"]
    copy = tmp_path / "pricing.py"
    copy.write_text("modified")
    monkeypatch.setattr(policy, "SOURCE", copy)
    with pytest.raises(ValueError, match="hash"):
        policy.payload()
    monkeypatch.setattr(policy, "SOURCE", tmp_path / "absent")
    with pytest.raises(ValueError, match="location"):
        policy.payload()


def test_token_expiry(sandbox, tmp_path):
    first = approval.issue()
    second = approval.issue()
    assert not approval.consume(first)
    path = tmp_path / ".approvals/current"
    assert second not in path.read_text()
    stamp = time.time() - approval.TTL - 1
    os.utime(path, (stamp, stamp))
    assert not approval.consume(second)


def test_execution(sandbox):
    code = approval.issue()
    task = executor.authorize(code)
    with pytest.raises(PermissionError):
        executor.authorize(code)
    result = task(Mock())
    with pytest.raises(PermissionError):
        task(Mock())
    assert result["outcome"] == "failed" and result["exit_code"] == 1
    assert "fake-value" not in result["output"]
    assert result["cleanup"] == "confirmed"
    start = sandbox.call_args_list[-2]
    assert result["execution_id"] == sandbox.call_args_list[-3].args[0][2]
    assert len(start.args[0][-1]) == 64
    assert start.kwargs["stdin"] == policy.payload()
    assert start.kwargs["timeout"] == 15 and start.kwargs["limit"] == 16384
    assert sandbox.call_args.args[0] == ["rm", "--force", start.args[0][-1]]


@pytest.mark.parametrize(
    ("error", "outcome"),
    [
        (InterruptedError(), "cancelled"),
        (TimeoutError(), "timeout"),
        (OverflowError(), "output_limit"),
        (OSError(), "error"),
    ],
)
def test_stop_and_cleanup(sandbox, error, outcome):
    sandbox.side_effect = [
        (0, json.dumps(INFO)),
        (0, json.dumps([policy.IMAGE])),
        (0, b"a" * 64),
        error,
        (1, b""),
        (0, b""),
    ]
    result = executor.authorize(approval.issue())(Mock())
    assert result["outcome"] == outcome
    assert result["cleanup"] == "confirmed"
    assert result["truncated"] == (outcome == "output_limit")
    assert [c.args[0][0] for c in sandbox.call_args_list[-2:]] == ["rm", "ps"]


def test_create_error_and_failed_cleanup(sandbox):
    sandbox.side_effect = [
        (0, json.dumps(INFO)),
        (0, json.dumps([policy.IMAGE])),
        (1, b"bad"),
        TimeoutError(),
    ]
    result = executor.authorize(approval.issue())(Mock())
    assert result["cleanup"] == "unconfirmed" and result["outcome"] == "error"
    assert result["container"].startswith("codedetective-")


def test_worker_rechecks_status(sandbox):
    task = executor.authorize(approval.issue())
    sandbox.side_effect = FileNotFoundError
    assert task(Mock())["cleanup"] == "not needed"
    assert sandbox.call_count == 1


def test_recovery_requires_local_identity_and_label(sandbox):
    journal = settings.data / ".active-demo"
    name = policy.plan()[0]
    journal.write_text("wrong")
    assert not executor.reconcile()
    sandbox.assert_not_called()
    journal.write_text(name)
    sandbox.side_effect = [
        OSError(),
        (1, b""),
        (0, f"abcdef012345 {name} other".encode()),
        (0, f"abcdef012345 {name} pricing-v1".encode()),
        (0, b""),
    ]
    for _ in range(3):
        assert not executor.reconcile()
        assert journal.exists()
    assert executor.reconcile()
    assert sandbox.call_args.args[0] == ["rm", "--force", "abcdef012345"]
    assert not journal.exists()
    assert executor.reconcile()


def test_overlapping_approval_and_runner_denied(sandbox):
    code = approval.issue()
    with approval.exclusive("issue.lock"):
        assert not approval.consume(code)
    with approval.exclusive("runner.lock"), pytest.raises(BlockingIOError):
        executor.authorize(code)(Mock())
    assert not approval.consume(code)
    sandbox.assert_not_called()


def test_comparison_separate_consent_and_payloads(sandbox):
    baseline = approval.issue()
    with pytest.raises(PermissionError):
        executor.authorize(baseline, approval.COMPARE)
    engine = sandbox.side_effect

    def simulate(args, **kwargs):
        if args[0] == "start" and kwargs["stdin"] == policy.payload(True):
            return 0, b"Policy verified: mock\nPASS: pricing regression"
        return engine(args, **kwargs)

    sandbox.side_effect = simulate
    task = executor.authorize(approval.issue(approval.COMPARE), approval.COMPARE)
    result = task(Mock())
    assert result["outcome"] == "failed" and result["after"]["outcome"] == "passed"
    assert result["after"]["source_hash"] == policy.FIXED_DIGEST
    assert result["comparison"] == "regression passed after correction"
    assert len({c.args[0][-1] for c in sandbox.call_args_list if c.args[0][0] == "start"}) == 2
    with pytest.raises(ValueError):
        policy.correction(b"other")


def test_fixture_bisection_real_git_mock_docker(sandbox):
    engine = sandbox.side_effect

    def simulate(args, **kw):
        if args[0] == "start" and kw["stdin"] == policy.payload(True):
            return 0, b"Policy verified: mock\nPASS: pricing regression"
        return engine(args, **kw)

    sandbox.side_effect = simulate
    task = executor.authorize(approval.issue(approval.BISECT), approval.BISECT)
    result = task(Mock())
    assert result["candidate"] == "96a50ddd19ab8fc82066b272c227d084b4ed088c"
    assert [p["outcome"] for p in result["probes"]] == ["passed", "failed", "passed", "failed"]
    assert result["last_good"] == result["probes"][2]["revision"]
    assert all(p["cleanup"] == "confirmed" for p in result["probes"])


@pytest.mark.parametrize("failure", ["failed", "timeout", "missing"])
def test_inconclusive_bisection_stops(sandbox, monkeypatch, failure):
    def run(progress, fixed):
        return {
            "cleanup": "unconfirmed" if failure == "missing" else "confirmed",
            "outcome": failure,
        }

    monkeypatch.setattr(executor, "_execute", run)
    result = executor.authorize(approval.issue(approval.BISECT), approval.BISECT)(Mock())
    assert "candidate" not in result and len(result["probes"]) == 1
    assert result["comparison"] == "inconclusive"


def test_fractional_is_bound_and_checked(sandbox):
    code = approval.issue(approval.COUNTER)
    with pytest.raises(PermissionError):
        executor.authorize(code, approval.BISECT)
    engine = sandbox.side_effect

    def simulate(args, **kw):
        if args[0] == "start" and kw["stdin"] == policy.payload(fractional=True):
            return 1, b"Policy verified: mock\nexpected 180, got 199.9\nFAIL: pricing regression"
        return engine(args, **kw)

    sandbox.side_effect = simulate
    result = executor.authorize(code, approval.COUNTER)(Mock())
    assert result["comparison"].startswith("Prediction observed")
    assert result["after"]["source_hash"] == policy.DIGEST
    assert b"discount_total(200,0.1)" in policy.payload(fractional=True)
    assert b"discount_total(200,0.1)" not in policy.payload()


def test_create_collision_does_not_remove_foreign_container(sandbox):
    engine = sandbox.side_effect

    def collision(args, **kwargs):
        if args[0] == "create":
            return 1, b"conflict"
        if args[0] == "ps":
            name = (settings.data / ".active-demo").read_text()
            return 0, f"{'b' * 64} {name} unrelated".encode()
        return engine(args, **kwargs)

    sandbox.side_effect = collision
    result = executor.authorize(approval.issue())(Mock())
    assert result["cleanup"] == "unconfirmed" and result["outcome"] == "error"
    assert all(call.args[0][0] not in ("start", "rm") for call in sandbox.call_args_list)
    assert (settings.data / ".active-demo").exists()
