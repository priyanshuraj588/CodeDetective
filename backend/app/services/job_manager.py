import logging
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock

from ..database.connection import Job, Session
from ..ingestion.file_scanner import NoEligibleFiles

pool = ThreadPoolExecutor(max_workers=1)
pending = {}
lock = Lock()


def submit(kind, fn, *args):
    with lock:
        return _submit(kind, fn, *args)


def _submit(kind, fn, *args):
    if len(pending) >= 8 or (kind == "sandbox" and pending):
        raise ValueError("Queue full")
    with Session.begin() as db:
        job = Job(kind=kind, status="queued", result={})
        db.add(job)
        db.flush()
        jid = job.id
    cancel = pending[jid] = Event()

    def save(status, result):
        with Session.begin() as db:
            j = db.get(Job, jid)
            j.status = status
            j.result = result

    def work():
        deadline = time.monotonic() + 180

        def checkpoint():
            if cancel.is_set():
                raise InterruptedError()
            if time.monotonic() > deadline:
                raise TimeoutError()

        def progress(message):
            checkpoint()
            save("running", {"message": message})

        progress.checkpoint = checkpoint
        try:
            progress("Starting")
            result = fn(*args, progress)
            state = "done"
            if kind == "sandbox":
                state = {
                    "error": "failed",
                    "timeout": "timeout",
                    "cancelled": "cancelled",
                    "output_limit": "output_limit",
                }.get(result.get("after", result)["outcome"], "done")
            save(state, result)
        except NoEligibleFiles as exc:
            save(
                "failed",
                {"message": "No eligible Python files", "scan_diagnostics": exc.diagnostics},
            )
        except InterruptedError:
            save("cancelled", {})
        except TimeoutError:
            save("failed", {"message": "Job timed out"})
        except Exception as exc:  # noqa: BLE001 - persist terminal state at worker boundary
            logging.getLogger(__name__).error("Job %d failed (%s)", jid, type(exc).__name__)
            save(
                "failed",
                {"message": "Operation failed. Check source, limits and connectivity."},
            )
        finally:
            with lock:
                pending.pop(jid, None)

    pool.submit(work)
    return {"job": jid}


def request_cancel(jid):
    with lock:
        event = pending.get(jid)
        if event:
            event.set()
        return event is not None


def drain():
    """Cancel queued work and wait for the serial worker's cleanup before unlocking."""
    with lock:
        for event in pending.values():
            event.set()
        if not pending:
            return
        barrier = pool.submit(lambda: None)
    barrier.result()
