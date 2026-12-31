"""Bound output during execution. Never start a shell or inherit the caller's environment."""

import os
import selectors
import signal
import subprocess
import time
from tempfile import TemporaryFile


def bounded(
    argv, *, env, cwd=None, stdin=b"", limit=2_000_000, timeout=10, check=None, combine=False
):
    if (
        not argv
        or not os.path.isabs(argv[0])
        or not all(isinstance(x, str) and "\0" not in x for x in argv)
    ):
        raise ValueError("Invalid process arguments")
    with TemporaryFile() as source, selectors.DefaultSelector() as selector:
        source.write(stdin)
        source.seek(0)
        deadline = time.monotonic() + timeout
        with subprocess.Popen(
            argv,
            cwd=cwd,
            env=env,
            stdin=source,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT if combine else subprocess.DEVNULL,
            start_new_session=True,
        ) as child:
            selector.register(child.stdout, selectors.EVENT_READ)
            out = bytearray()
            try:
                while True:
                    if check:
                        check()
                    if time.monotonic() >= deadline:
                        raise TimeoutError
                    if not selector.select(0.1):
                        continue
                    part = os.read(child.stdout.fileno(), min(65536, limit + 1 - len(out)))
                    if not part:
                        if child.poll() is not None:
                            break
                        time.sleep(0.02)
                        continue
                    out.extend(part)
                    if len(out) > limit:
                        raise OverflowError(bytes(out[:limit]))
                return child.returncode, bytes(out)
            finally:
                if child.poll() is None:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
