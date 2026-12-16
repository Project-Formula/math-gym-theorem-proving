"""SQLite is authoritative. Request claims precede provider calls, receipts precede progress."""

import json
import sqlite3
import time
from pathlib import Path

from .answers import atomic, digest, encode


class Pending(RuntimeError):
    """A previous request may have executed. Never automatically replay."""


class Paused(RuntimeError):
    pass


class Ledger:
    def __init__(self, root, plan, *, create=False):
        self.root = Path(root)
        self.plan = plan
        path = self.root / "state.sqlite"
        if not create and (not path.exists() or not path.stat().st_size):
            raise ValueError("Missing ledger")
        self.db = sqlite3.connect(path, timeout=30)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS records(k TEXT PRIMARY KEY, v TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS calls(k TEXT PRIMARY KEY, actor TEXT, cost INTEGER, request TEXT,
                                       state TEXT, receipt TEXT);
        CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, stamp REAL, k TEXT, state TEXT);
        """)
        if create:
            self.db.execute("INSERT INTO records VALUES ('plan',?)", (encode(digest(plan)),))
            self.db.commit()
        if self.get("plan") != digest(plan):
            self.db.close()
            raise ValueError("Changed plan")
        self.session_calls = 0
        self.max_count = None
        self.gate = None

    def get(self, k):
        row = self.db.execute("SELECT v FROM records WHERE k=?", (k,)).fetchone()
        return json.loads(row[0]) if row else None

    def log(self, k, state):
        self.db.execute("INSERT INTO events(stamp,k,state) VALUES (?,?,?)", (time.time(), k, state))

    def put(self, k, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO records VALUES (?,?)", (k, encode(value)))
            self.log(k, value.get("status", "saved") if isinstance(value, dict) else "saved")

    def known(self, key):
        return self.db.execute("SELECT state FROM calls WHERE k=?", (key,)).fetchone()

    def can_start(self):
        if (
            self.max_count is not None
            and self.db.execute("SELECT count(*) FROM calls").fetchone()[0] >= self.max_count
        ):
            raise Paused("Invocation limit reached")
        if (self.root / "STOP").exists():
            raise Paused("STOP")

    def reconcile(self, key, evidence):
        # A manual declaration by the operator after checking the provider ledger.
        # Do not permit changing a received response, even when it was invalid.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            claim = self.db.execute(
                "SELECT actor,cost,request,state FROM calls WHERE k=?", (key,)
            ).fetchone()
            if not claim or claim[-1] != "started":
                raise ValueError("No unresolved claim")
            if (
                evidence.get("request_digest") != claim[2]
                or not evidence.get("reference")
                or evidence.get("outcome") != "confirmed_not_executed"
            ):
                raise ValueError("Require matching receipt and proof of non-execution")
            record = "void/" + key + "/" + digest(evidence)
            self.db.execute(
                "INSERT INTO records VALUES (?,?)",
                (record, encode({"claim": claim, "evidence": evidence})),
            )
            self.db.execute("DELETE FROM calls WHERE k=?", (key,))
            self.log(key, "confirmed_not_executed")

    def request(self, k, actor, body, timeout, provider, limit):
        # The current countdown can change between restarts. Interaction identity is the
        # frozen slot + turn, not a new paid request for each timestamp.
        rec = self.db.execute("SELECT state,receipt FROM calls WHERE k=?", (k,)).fetchone()
        if rec:
            if rec[0] != "done":
                raise Pending(k)
            return json.loads(rec[1])
        if self.gate is not None:
            start = time.monotonic()
            if not self.gate.acquire(timeout=timeout):
                raise Paused("Waiting for relay exhausted the request deadline")
            try:
                remaining = timeout - (time.monotonic() - start)
                if remaining <= 0:
                    raise Paused("Relay deadline")
                return self._send(k, actor, body, remaining, provider, limit)
            finally:
                self.gate.release()
        return self._send(k, actor, body, timeout, provider, limit)

    def _send(self, k, actor, body, timeout, provider, limit):
        if (self.root / "STOP").exists() or self.session_calls >= limit:
            raise Paused("Stopped or reached the invocation limit")
        cost = self.plan["ceilings"][actor]
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if (
                self.max_count is not None
                and self.db.execute("SELECT count(*) FROM calls").fetchone()[0] >= self.max_count
            ):
                raise Paused("Invocation limit reached")
            reserved = self.db.execute("SELECT coalesce(sum(cost),0) FROM calls").fetchone()[0]
            if reserved + cost > self.plan["budget_micros"]:
                raise Paused("Campaign reservation ceiling reached")
            self.db.execute(
                "INSERT INTO calls VALUES (?,?,?,?,'started',NULL)", (k, actor, cost, digest(body))
            )
            self.log(k, "started")
        self.session_calls += 1
        response = provider(actor, body, timeout)
        response["received_at"] = time.time()
        with self.db:
            self.db.execute(
                "UPDATE calls SET state='done',receipt=? WHERE k=?", (encode(response), k)
            )
            self.log(k, "done")
        return response

    def export(self):
        rows = self.db.execute("SELECT seq,stamp,k,state FROM events ORDER BY seq")
        atomic(
            self.root / "events.jsonl",
            "".join(
                encode({"seq": i, "time": t, "id": k, "state": s}) + "\n" for i, t, k, s in rows
            ),
        )
        usage = {}
        for actor, receipt in self.db.execute("SELECT actor,receipt FROM calls WHERE state='done'"):
            tokens = json.loads(receipt)["usage"]
            totals = usage.setdefault(actor, {"prompt_tokens": 0, "completion_tokens": 0})
            for k in totals:
                totals[k] += tokens[k]
        return {
            "tokens_by_provider": usage,
            "requests": self.db.execute("SELECT count(*) FROM calls").fetchone()[0],
            "reserved_micros": self.db.execute(
                "SELECT coalesce(sum(cost),0) FROM calls"
            ).fetchone()[0],
            "unresolved": [
                {"id": k, "request_digest": d}
                for k, d in self.db.execute("SELECT k,request FROM calls WHERE state='started'")
            ],
        }

    def close(self):
        self.db.close()


def inspect(root):
    # A read-only snapshot remains available while an invocation holds the dispatch lock.
    db = sqlite3.connect((root / "state.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("BEGIN")
        plan = json.loads((root / "plan.lock.json").read_text())
        if db.execute("SELECT v FROM records WHERE k='plan'").fetchone()[0] != encode(digest(plan)):
            raise ValueError("Ledger does not match plan")

        def states(stage):
            return dict(
                db.execute(
                    "SELECT json_extract(v,'$.status'),count(*) FROM records WHERE k LIKE ? GROUP BY 1",
                    (stage + "/%",),
                )
            )

        reserved = db.execute("SELECT coalesce(sum(cost),0) FROM calls").fetchone()[0]
        return {
            "mode": plan["mode"],
            "solve": states("solve"),
            "review": states("review"),
            "reserved_micros": reserved,
            "solve_slots": len(plan["tasks"]) * len(plan["actors"]),
            "review_slots": len(plan["tasks"])
            * len(plan["actors"]) ** 2
            * plan["review"]["repetitions"],
            "no_answer_slots": db.execute(
                "SELECT count(*) FROM records WHERE k LIKE 'solve/%' AND json_extract(v,'$.choice.status')='no_answer'"
            ).fetchone()[0]
            * len(plan["actors"])
            * plan["review"]["repetitions"],
            "calls": dict(db.execute("SELECT state,count(*) FROM calls GROUP BY state")),
            "in_flight_or_pending": [
                {"id": k, "request_digest": d}
                for k, d in db.execute("SELECT k,request FROM calls WHERE state='started'")
            ],
        }
    finally:
        db.close()
