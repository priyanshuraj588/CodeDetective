import logging
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from ..database.connection import Job, Session

pool = ThreadPoolExecutor(max_workers=1)
pending = {}


def submit(kind, fn, *args):
    if len(pending) >= 8:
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

        def progress(message):
            if cancel.is_set():
                raise InterruptedError()
            if time.monotonic() > deadline:
                raise TimeoutError()
            save("running", {"message": message})

        try:
            progress("Starting")
            save("done", fn(*args, progress))
        except InterruptedError:
            save("cancelled", {})
        except TimeoutError:
            save("failed", {"message": "Job timed out"})
        except Exception as exc:  # noqa: BLE001 - persist terminal state at worker boundary
            logging.getLogger(__name__).error("Job %d failed (%s)", jid, type(exc).__name__)
            save(
                "failed",
                {
                    "message": str(exc)[:160]
                    if type(exc) is ValueError
                    else "Operation failed. Check source, limits and connectivity."
                },
            )
        finally:
            pending.pop(jid, None)

    pool.submit(work)
    return {"job": jid}
