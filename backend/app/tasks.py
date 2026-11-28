import logging
import threading
from collections.abc import Callable

from .db import SessionLocal

log = logging.getLogger("signalstack.tasks")


def run_bg(fn: Callable, *args) -> threading.Thread:
    """Run fn(db, *args) in a background thread with its own DB session."""
    def _target():
        db = SessionLocal()
        try:
            fn(db, *args)
        except Exception:
            log.exception("background task failed")
        finally:
            db.close()
    t = threading.Thread(target=_target, daemon=True)
    t.start()
    return t
