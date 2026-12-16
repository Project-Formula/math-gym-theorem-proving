"""Bound local capacity independently of cloud lanes. A session has one immutable owner."""

import threading
import time
from collections import deque
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass

from .state import Paused


@dataclass
class Slot:
    owner: object = None
    session: object = None

    def close(self):
        if self.session is not None:
            self.session.close()
            self.session = self.owner = None


class LeanPool:
    """FIFO admission, with actor/attempt affinity for idle resident compilers."""

    def __init__(self, capacity, *, search=False):
        self.search = search
        self.queue = "search_queue_seconds" if search else "lean_queue_seconds"
        if search and (type(capacity) is not int or capacity not in (1, 2)):
            raise ValueError("Search concurrency must be 1 or 2")
        if type(capacity) is not int or not 1 <= capacity <= 5:
            raise ValueError("Lean concurrency must be 1–5")
        self.condition = threading.Condition()
        self.idle = [Slot() for _ in range(capacity)]
        self.waiters = deque()
        self.failed = False

    def acquire(self, owner, stopped):
        ticket = object()
        with self.condition:
            self.waiters.append(ticket)
            try:
                while True:
                    if self.failed or stopped():
                        raise Paused("Local worker unavailable or stopped")
                    if self.idle and self.waiters[0] is ticket:
                        # Reuse only the exact attempt, otherwise take the oldest idle slot.
                        index = next((i for i, s in enumerate(self.idle) if s.owner == owner), 0)
                        return self.idle.pop(index)
                    self.condition.wait(0.25)
            finally:
                self.waiters.remove(ticket)
                self.condition.notify_all()

    @contextmanager
    def lease(self, db, key, factory, args):
        owner = (key, *args)
        start = time.monotonic()
        try:
            slot = self.acquire(owner, lambda: (db.root / "STOP").exists())
        except Paused:
            db.overhead(key, self.queue, time.monotonic() - start)
            raise
        try:
            db.overhead(key, self.queue, time.monotonic() - start)
            if slot.owner != owner:
                start = time.monotonic()
                try:
                    # Destroy the old worker before opening a new UUID-scoped workspace.
                    slot.close()
                    slot.session = factory(*args)
                    slot.owner = owner
                except Exception:
                    db.overhead(key, "fault_seconds", time.monotonic() - start)
                    raise
                db.overhead(key, "setup_seconds", time.monotonic() - start)
            if (db.root / "STOP").exists():
                raise Paused("STOP")
            yield slot
            if self.search:
                slot.close()
        except BaseException:
            # A dead or timed-out compiler may have unread replies. Never reuse it.
            try:
                slot.close()
            except Exception:
                with self.condition:
                    self.failed = True
                raise
            raise
        finally:
            with self.condition:
                self.idle.append(slot)
                self.condition.notify_all()

    def close(self):
        # The executor joins every lane before shutdown.
        with ExitStack() as callbacks:
            for slot in self.idle:
                callbacks.callback(slot.close)
