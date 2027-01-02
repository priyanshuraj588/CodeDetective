"""Constants deliberately unavailable to HTTP input, model output and environment overrides."""

import hashlib
import os
from pathlib import Path
from uuid import uuid4

IMAGE = "docker.io/library/python@sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d"
SOURCE = Path(__file__).resolve().parents[3] / "examples/buggy-demo-repository/pricing.py"
DIGEST = "75df22d289ccab565d9bc7a22f8c500880c2a0bbd35e573802be21af82ca071a"
LIMITS = {
    "cpu": 0.5,
    "memory_mib": 128,
    "pids": 32,
    "seconds": 15,
    "output_bytes": 16384,
    "workspace_mib": 8,
}
PREFIX = "codedetective-"

# The trusted preamble runs in isolated Python inside the container only.
# Check kernel-observed limits before letting the fixed authored source run.
PREAMBLE = b"""
import os, signal, socket
from pathlib import Path
signal.alarm(12)
def require(condition):
    if not condition:
        raise SystemExit("Container policy check failed")
def read(name):
    return (Path('/sys/fs/cgroup')/name).read_text().strip()
require(os.getuid()==65532 and os.getgid()==65532)
require(os.statvfs('/').f_flag & os.ST_RDONLY)
require(not Path('/var/run/docker.sock').exists())
require({name for _,name in socket.if_nameindex()} <= {'lo'})
flags=dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
require(int(flags['NoNewPrivs'])==1 and int(flags['CapEff'],16)==0 and int(flags['Seccomp'])==2)
require(int(read('memory.max'))<=134217728 and int(read('pids.max'))<=32)
quota,period=map(int,read('cpu.max').split())
require(quota*2<=period)
require(os.getcwd()=='/work' and os.access('/work',os.W_OK))
print('Policy verified: uid=65532, network=none, read-only root, no capabilities, seccomp, CPU/memory/PID limits',flush=True)
"""
REGRESSION = b"""
actual=discount_total(200,10)
print(f"discount_total(200, 10) expected 180, got {actual}",flush=True)
if actual!=180:
    print("FAIL: pricing regression",flush=True)
    raise SystemExit(1)
print("PASS: pricing regression",flush=True)
"""


FIXED_DIGEST = "4f4eeb9d7fdb400b18e6e5459ccae71acfa3fa10e4369112d149d701a19d93cd"


def correction(body):
    if hashlib.sha256(body).hexdigest() != DIGEST:
        raise ValueError("Unexpected baseline")
    fixed = body.replace(b"subtotal - percent", b"subtotal - subtotal * percent / 100")
    if hashlib.sha256(fixed).hexdigest() != FIXED_DIGEST:
        raise ValueError("Unexpected correction")
    return fixed


def source_bytes(fixed=False):
    if SOURCE.resolve() != SOURCE or not SOURCE.is_file() or SOURCE.stat().st_size > 4096:
        raise ValueError("Untrusted demo location")
    with os.fdopen(os.open(SOURCE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        body = source.read(4097)
    if hashlib.sha256(body).hexdigest() != DIGEST:
        raise ValueError("Demo hash mismatch")
    return correction(body) if fixed else body


def payload(fixed=False, fractional=False):
    test = REGRESSION
    if fractional:
        test = REGRESSION.replace(b"200,10", b"200,0.1").replace(b"200, 10", b"200, 0.1")
    return PREAMBLE + source_bytes(fixed) + test


def plan():
    name = PREFIX + uuid4().hex
    return name, [
        "create",
        "--name",
        name,
        "--label",
        "io.codedetective.demo=pricing-v1",
        "--rm",
        "--pull=never",
        "--interactive",
        "--network=none",
        "--ipc=none",
        "--cgroupns=private",
        "--read-only",
        "--user=65532:65532",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--cpus=0.5",
        "--memory=128m",
        "--memory-swap=128m",
        "--pids-limit=32",
        "--ulimit=nofile=64:64",
        "--ulimit=core=0",
        "--log-driver=none",
        "--tmpfs=/work:rw,noexec,nosuid,nodev,size=8m,mode=1777",
        "--workdir=/work",
        "--entrypoint=/usr/bin/env",
        IMAGE,
        "-i",
        "PATH=/usr/local/bin:/usr/bin:/bin",
        "HOME=/work",
        "TMPDIR=/work",
        "/usr/local/bin/python",
        "-I",
        "-B",
        "-u",
        "-",
    ]
