"""SQLite is authoritative. Request claims precede provider calls, receipts precede progress."""

import json
import sqlite3
import time
from pathlib import Path
from urllib.error import HTTPError

from .answers import atomic, digest, encode


class Pending(RuntimeError):
    """A previous request may have executed. Never automatically replay."""


class Paused(RuntimeError):
    pass


def elapsed_summary(state, overhead, budget):
    """Only completed work consumes the budget. Civil time is diagnostic."""
    model = state["provider_seconds"]
    tools = state["tool_seconds"]
    now = time.time()
    elapsed = max(0, state.get("ended_at", now) - state["started_at"])
    if "paused_at" in state:
        overhead = dict(overhead)
        overhead["paused_seconds"] += max(0, now - state["paused_at"])
    active = model + tools
    return {
        "elapsed_seconds": elapsed,
        "provider_seconds": model,
        "tool_seconds": tools,
        "search_seconds": state.get("search_seconds", 0.0),
        "active_seconds": min(active, budget),
        "remaining_seconds": max(0, budget - active),
        "overrun_seconds": max(0, active - budget),
        **overhead,
        "other_elapsed_seconds": max(0, elapsed - active - sum(overhead.values())),
    }


def timing_records(conn, plan):
    budget = plan["protocol"]["limits"].get("active_seconds")
    if budget is None:
        return {}
    rows = conn.execute(
        "SELECT s.k, s.v, o.v FROM records s LEFT JOIN records o ON o.k='overhead/'||s.k "
        "WHERE s.k LIKE 'solve/%'"
    )
    return {
        k: elapsed_summary(
            json.loads(state), json.loads(overhead) if overhead else empty_overhead(), budget
        )
        for k, state, overhead in rows
    }


def empty_overhead():
    return {
        "relay_queue_seconds": 0.0,
        "lean_queue_seconds": 0.0,
        "search_queue_seconds": 0.0,
        "setup_seconds": 0.0,
        "fault_seconds": 0.0,
        "paused_seconds": 0.0,
    }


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

    def overhead(self, slot, category, duration):
        # Each attempt has one owner. Keep waits even if the next dispatch is refused.
        key = "overhead/" + slot
        totals = self.get(key) or empty_overhead()
        totals[category] += max(0, duration)
        self.put(key, totals)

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
            try:
                while not self.gate.acquire(timeout=0.25):
                    if (self.root / "STOP").exists():
                        raise Paused("Stopped while queued for relay")
            except Paused:
                if k.startswith("solve/"):
                    self.overhead(
                        k.rsplit("/", 1)[0], "relay_queue_seconds", time.monotonic() - start
                    )
                raise
            try:
                if k.startswith("solve/"):
                    self.overhead(
                        k.rsplit("/", 1)[0], "relay_queue_seconds", time.monotonic() - start
                    )
                return self._send(k, actor, body, timeout, provider, limit)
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
        start = time.monotonic()
        try:
            response = provider(actor, body, timeout)
        except Exception as exc:
            # Keep responses and headers out of error records. Preserve the claim
            # even on non-2xx responses until the operator confirms non-execution.
            failure = {"status": "unresolved", "type": type(exc).__name__}
            if isinstance(exc, HTTPError):
                failure["http_status"] = exc.code
            self.put("dispatch_error/" + k, failure)
            if k.startswith("solve/"):
                self.overhead(k.rsplit("/", 1)[0], "fault_seconds", time.monotonic() - start)
            raise
        # Persist this duration atomically with the receipt for replay after a crash.
        response = dict(
            response, provider_seconds=time.monotonic() - start, received_at=time.time()
        )
        rates = self.plan["protocol"].get("pilot_cost")
        if rates:
            usage = response["usage"]
            cost = (
                usage["prompt_tokens"] * rates["input"]
                + usage["completion_tokens"] * rates["output"]
            )
        with self.db:
            self.db.execute(
                "UPDATE calls SET state='done',receipt=?,cost=? WHERE k=?",
                (encode(response), cost, k),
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
            "scheduling": self.get("latest_scheduling"),
            "timing": timing_records(self.db, self.plan),
            "requests": self.db.execute("SELECT count(*) FROM calls").fetchone()[0],
            "reserved_micros": self.db.execute(
                "SELECT coalesce(sum(cost),0) FROM calls"
            ).fetchone()[0],
            "unresolved": [
                {"id": k, "request_digest": d, "error": self.get("dispatch_error/" + k)}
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

        schedule = db.execute("SELECT v FROM records WHERE k='latest_scheduling'").fetchone()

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
            "timing": timing_records(db, plan),
            "scheduling": json.loads(schedule[0]) if schedule else None,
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
                {"id": k, "request_digest": d, "error": json.loads(error) if error else None}
                for k, d, error in db.execute(
                    "SELECT c.k,c.request,e.v FROM calls c LEFT JOIN records e ON e.k='dispatch_error/'||c.k WHERE c.state='started'"
                )
            ],
        }
    finally:
        db.close()
