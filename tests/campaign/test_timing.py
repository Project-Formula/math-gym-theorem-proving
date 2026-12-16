"""Offline scheduling and time accounting regressions. No live route or container."""

import json
import tempfile
import threading
import time
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from harness.campaign import campaign, demo
from harness.campaign.answers import simple
from harness.campaign.resources import LeanPool
from harness.campaign.solve import CheckLimit, PublicSession, solve
from harness.campaign.state import Paused, Pending, inspect
from harness.lean_tasks.eval_worker import tool_deadline

TASK = "combinatorics/chowla-residue-sumsets"
KEY = "solve/" + TASK + "/gpt/a01"
CODE = "import Foundation\ntheorem Local.test : True := by trivial"
fixture = demo.fixture


def reply(*names):
    value = fixture("minimax", {"tools": [], "messages": []}, 1)
    value["message"]["tool_calls"] = [
        {
            "id": str(i),
            "function": {
                "name": name,
                "arguments": json.dumps(
                    simple(CODE) if name in ("save_progress", "submit_research") else {"code": CODE}
                ),
            },
        }
        for i, name in enumerate(names)
    ]
    return value


class Clock:
    now = 100

    def advance(self, seconds):
        self.now += seconds

    def time(self):
        return self.now

    monotonic = time


class FairClockTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "run"
        self.plan = campaign.create(self.root, demo_tasks=[TASK])
        self.row = self.plan["tasks"][0]
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("network")))

    def manual_clock(self):
        clock = Clock()
        for module in ("state", "resources", "solve"):
            self.enterContext(patch("harness.campaign." + module + ".time", clock))
        return clock

    def test_five_cloud_lanes_independent_of_local_limit(self):
        barrier = threading.Barrier(5, timeout=5)
        lock = threading.Lock()
        slots_full = threading.Event()
        live = set()
        seen = set()
        peaks = []

        class Session:
            def __init__(self, folder, task, sha):
                self.actor = folder.parent.name
                with lock:
                    live.add(self)
                    peaks.append(len(live))
                    if len(live) == 2:
                        slots_full.set()

            def call(self, name, args, seconds):
                if not slots_full.wait(5):
                    raise AssertionError("Local tools unexpectedly serialized")
                time.sleep(0.018)
                return {"actor": self.actor}

            def close(self):
                with lock:
                    live.remove(self)

        def model(actor, body, seconds):
            if body["messages"][-2]["role"] == "tool":
                self.assertEqual(json.loads(body["messages"][-2]["content"])["actor"], actor)
                return reply("submit_research")
            with lock:
                seen.add(actor)
            barrier.wait()
            return reply("check_lean")

        with (
            campaign.opened(self.root) as db,
            patch.object(demo, "fixture", model),
            patch.object(demo, "Session", Session),
        ):
            campaign.execute(db, "solve", limit=10, lean_parallel=2)
            self.assertFalse(live)
            self.assertEqual(seen, set(self.plan["actors"]))
            self.assertEqual(max(peaks), 2)
            info = inspect(self.root)
            self.assertEqual(
                info["scheduling"],
                {"parallel": 5, "relay_limit": 2, "lean_parallel": 2, "search_parallel": 1},
            )
            self.assertEqual(info["solve"], {"sealed": 5})
            self.assertTrue(any(t["lean_queue_seconds"] > 0.005 for t in info["timing"].values()))

    def test_queues_longer_than_eight_hours_and_setup_are_free(self):
        clock = self.manual_clock()

        class Gate:
            def acquire(self, timeout):
                clock.advance(40000)
                return True

            def release(self):
                pass

        class Sessions(LeanPool):
            def acquire(self, *args):
                clock.advance(30000)
                return super().acquire(*args)

        class Session(demo.Session):
            def __init__(self, *args):
                clock.advance(120)

            def call(self, name, args, seconds):
                clock.advance(13)
                return {"compiled": False}

        times = []

        def model(actor, body, seconds):
            times.append(seconds)
            clock.advance(7)
            return reply("check_lean" if len(times) == 1 else "submit_research")

        with campaign.opened(self.root) as db:
            pool = Sessions(1)
            self.addCleanup(pool.close)
            db.gate = Gate()
            state = solve(db, self.row, "gpt", model, 2, Session, pool)
            self.assertEqual(times, [28800, 28780])
            t = state["timing"]
            self.assertEqual(t["active_seconds"], 27)
            self.assertEqual(t["remaining_seconds"], 28773)
            self.assertEqual(t["relay_queue_seconds"], 80000)
            self.assertEqual(t["lean_queue_seconds"], 30000)
            self.assertEqual(t["setup_seconds"], 120)
            self.assertEqual(t["elapsed_seconds"], 110147)
            self.assertEqual(inspect(self.root)["timing"][KEY], t)

    def test_worker_failure_and_resume_keep_the_tool_cursor(self):
        clock = self.manual_clock()
        invocations = []
        checks = []

        def model(actor, body, seconds):
            invocations.append(seconds)
            clock.advance(5)
            if len(invocations) == 1:
                return reply("save_progress", "check_lean", "check_lean")
            return reply("submit_research")

        class Session(demo.Session):
            def call(self, name, args, seconds):
                checks.append(seconds)
                if len(checks) == 2:
                    clock.advance(55)
                    raise RuntimeError("worker exit")
                clock.advance(3)
                return {"compiled": True}

        with campaign.opened(self.root) as db:
            with self.assertRaisesRegex(RuntimeError, "worker exit"):
                solve(db, self.row, "gpt", model, 5, Session)
            self.assertTrue((self.root / "STOP").exists())
            self.assertEqual(db.get(KEY)["tools"], 2)
            self.assertEqual(inspect(self.root)["solve"], {"paused": 1})
            self.assertEqual(len(db.get(KEY)["pending_calls"]), 1)
            self.assertEqual(inspect(self.root)["timing"][KEY]["active_seconds"], 8)
        clock.advance(36000)
        (self.root / "STOP").unlink()
        with campaign.opened(self.root) as db:
            state = solve(db, self.row, "gpt", model, 5, Session)
            self.assertEqual(state["timing"]["fault_seconds"], 55)
            self.assertEqual(state["timing"]["paused_seconds"], 36000)
            self.assertEqual(state["timing"]["active_seconds"], 16)
            self.assertEqual(state["tools"], 4)
            self.assertEqual(state["tokens"], 2)
            self.assertEqual(invocations, [28800, 28789])
            self.assertEqual(len(checks), 3)

    def test_lost_provider_receipt_is_blocked_until_reconciled(self):
        clock = self.manual_clock()

        def bad(*args):
            clock.advance(5000)
            raise TimeoutError("connection lost")

        with campaign.opened(self.root) as db:
            with self.assertRaises(TimeoutError):
                solve(db, self.row, "gpt", bad, 5, demo.Session)
            with self.assertRaises(Pending):
                solve(db, self.row, "gpt", bad, 5, demo.Session)
            rec = db.export()["unresolved"][0]
            db.reconcile(
                rec["id"], {**rec, "reference": "offline", "outcome": "confirmed_not_executed"}
            )
            (self.root / "STOP").unlink()

            def recovered(actor, body, timeout):
                self.assertEqual(timeout, 28800)
                clock.advance(4)
                return reply("submit_research")

            t = solve(db, self.row, "gpt", recovered, 5, demo.Session)["timing"]
            self.assertEqual(t["fault_seconds"], 5000)
            self.assertEqual(t["active_seconds"], 4)

    def test_cached_receipt_is_charged_once_after_interrupt(self):
        clock = self.manual_clock()

        def model(*args):
            clock.advance(19)
            return reply("submit_research")

        with campaign.opened(self.root) as db:
            original = db.put

            def crash(k, v):
                if k == KEY and v["turn"] == 1:
                    raise InterruptedError("after receipt")
                original(k, v)

            with patch.object(db, "put", crash), self.assertRaises(InterruptedError):
                solve(db, self.row, "gpt", model, 1, demo.Session)
            self.assertEqual(db.get(KEY)["turn"], 0)
            (self.root / "STOP").unlink()
            clock.advance(99999)
            state = solve(
                db, self.row, "gpt", Mock(side_effect=AssertionError("replayed")), 1, demo.Session
            )
            self.assertEqual(state["timing"]["active_seconds"], 19)
            self.assertEqual(state["tokens"], 1)
            self.assertEqual(db.export()["requests"], 1)

    def test_compute_timeout_counts_and_retires_compiler(self):
        clock = self.manual_clock()
        leases = []

        class Session(demo.Session):
            def __init__(self, *args):
                leases.append(self)

            def call(self, name, args, seconds):
                if len(leases) == 1:
                    clock.advance(605)
                    raise CheckLimit
                clock.advance(6)
                return {"compiled": True}

        with campaign.opened(self.root) as db:
            state = solve(
                db,
                self.row,
                "gpt",
                lambda *args: reply("check_lean", "check_lean", "submit_research"),
                1,
                Session,
            )
            self.assertEqual(len(leases), 2)
            self.assertEqual(state["timing"]["tool_seconds"], 606)
            self.assertEqual(state["timing"]["fault_seconds"], 0)

    def test_expired_tool_cannot_enable_late_submission(self):
        clock = self.manual_clock()

        def model(*args):
            clock.advance(28799.75)
            return reply("check_lean", "submit_research")

        budgets = []

        class Session(demo.Session):
            def call(self, name, args, seconds):
                budgets.append(seconds)
                clock.advance(1)
                return {}

        with campaign.opened(self.root) as db:
            state = solve(db, self.row, "gpt", model, 1, Session)
            self.assertEqual(budgets, [0.25])
            self.assertEqual(state["termination"], "time_budget")
            self.assertEqual(state["timing"]["active_seconds"], 28800)
            self.assertEqual(state["tools"], 1)
            self.assertNotEqual(state["choice"]["status"], "submitted")

    def test_late_provider_reply_consumes_usage_without_submission(self):
        clock = self.manual_clock()

        def late(*args):
            clock.advance(28801)
            return reply("submit_research")

        with campaign.opened(self.root) as db:
            state = solve(db, self.row, "gpt", late, 1, demo.Session)
            self.assertEqual(state["timing"]["remaining_seconds"], 0)
            self.assertEqual(state["timing"]["overrun_seconds"], 1)
            self.assertEqual(state["timing"]["active_seconds"], 28800)
            self.assertEqual(state["termination"], "time_budget")
            self.assertEqual(state["tokens"], 1)
            self.assertEqual(state["choice"]["status"], "no_answer")

    def test_attempt_owns_worker_until_eviction_and_uuid_paths_never_repeat(self):
        with campaign.opened(self.root) as db, patch("harness.campaign.solve.Worker") as cls:
            cls.return_value.call.return_value = {"result": {"task_sha256": "hash"}}
            pool = LeanPool(1)
            self.addCleanup(pool.close)
            sessions = []
            for owner in ("one", "one", "two", "one"):
                args = (self.root / owner, TASK, "hash")
                with pool.lease(db, owner, lambda *a: PublicSession({}, *a), args) as slot:
                    sessions.append(slot.session)
            self.assertIs(sessions[0], sessions[1])
            self.assertIsNot(sessions[1], sessions[2])
            self.assertIsNot(sessions[0], sessions[3])
            self.assertEqual(cls.return_value.close.call_count, 2)
            paths = [c.args[1] for c in cls.call_args_list]
            self.assertEqual(len(set(paths)), 3)
            self.assertEqual([p.parent.parent.name for p in paths], ["one", "two", "one"])

    def test_worker_clock_ignores_idle_and_preserves_old_protocol(self):
        limits = self.plan["protocol"]["limits"]
        with patch("harness.lean_tasks.eval_worker.time.monotonic", return_value=50000):
            self.assertEqual(tool_deadline(limits, {}, {"active_seconds": 15}), 50015)
            for invalid in (0, -1, 601, True, None):
                with self.assertRaises(ValueError):
                    tool_deadline(limits, {}, {"active_seconds": invalid})
            with self.assertRaises(TimeoutError):
                tool_deadline({"wall_seconds": 7200}, {"deadline": 32000}, {"active_seconds": 500})
            self.assertEqual(tool_deadline({"wall_seconds": 7200}, {"deadline": 50100}, {}), 50100)

    def test_pause_while_waiting_for_relay_does_not_spend_or_dispatch(self):
        clock = self.manual_clock()

        class Gate:
            def acquire(inner, timeout):
                clock.advance(12345)
                (self.root / "STOP").touch()
                return False

        with campaign.opened(self.root) as db:
            db.gate = Gate()
            with self.assertRaises(Paused):
                solve(
                    db, self.row, "gpt", Mock(side_effect=AssertionError("sent")), 1, demo.Session
                )
            self.assertEqual(db.export()["requests"], 0)
            info = inspect(self.root)["timing"][KEY]
            self.assertEqual(info["relay_queue_seconds"], 12345)
            self.assertEqual(info["remaining_seconds"], 28800)

    def test_invalid_capacity_rejected_before_dispatch(self):
        with campaign.opened(self.root) as db:
            for cap in (0, 6, True):
                with self.assertRaises(ValueError):
                    campaign.execute(db, "solve", limit=8, lean_parallel=cap)
            self.assertEqual(db.export()["requests"], 0)

    def test_lazy_preparation_is_not_compiler_time(self):
        clock = self.manual_clock()
        ops = []

        def handle(request, timeout=None):
            ops.append(request["op"])
            if request["op"] == "select":
                return {"result": {"task_sha256": self.row["task_sha256"]}}
            if request["op"] == "prepare_check":
                clock.advance(700)
                return {"result": {"ready": True}}
            self.assertEqual(request["active_seconds"], 600)
            clock.advance(2)
            return {"result": {"compiled": True}}

        def session(*args):
            return PublicSession({}, *args)

        with campaign.opened(self.root) as db, patch("harness.campaign.solve.Worker") as cls:
            cls.return_value.call.side_effect = handle
            state = solve(
                db,
                self.row,
                "gpt",
                lambda *args: reply("read_file", "check_lean", "check_lean", "submit_research"),
                1,
                session,
            )
            self.assertEqual(ops, ["select", "tool", "prepare_check", "tool", "tool"])
            self.assertEqual(state["timing"]["setup_seconds"], 700)
            self.assertEqual(state["timing"]["active_seconds"], 6)

    def test_worker_serves_reads_before_compiler_and_forbids_reselection(self):
        import io
        from contextlib import redirect_stdout

        from harness.lean_tasks import eval_worker

        commands = [
            {"op": "select", "task": TASK},
            {
                "op": "tool",
                "name": "read_file",
                "arguments": {"path": "/task/Task.lean", "start_line": 1, "end_line": 2},
                "active_seconds": 25,
            },
            {"op": "select", "task": "another"},
            {"op": "prepare_check"},
            {"op": "tool", "name": "check_lean", "arguments": {"code": CODE}, "active_seconds": 20},
            {"op": "close"},
        ]
        stdout = io.StringIO()
        stdin = io.StringIO("".join(json.dumps(q) + "\n" for q in commands))
        release = {"role": "public", "task_ids": [TASK, "another"]}
        with (
            redirect_stdout(stdout),
            patch("sys.stdin", stdin),
            patch.object(eval_worker, "describe", return_value=release),
            patch.object(eval_worker, "load_protocol", return_value=self.plan["protocol"]),
            patch.object(eval_worker, "SharedCompiler") as compiler,
        ):
            compiler.return_value.check.return_value = {"compiled": True}
            eval_worker.serve(self.root / "local")
        out = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(out[2]["result"]["path"], "/task/Task.lean")
        self.assertEqual(out[3]["error"]["type"], "ValueError")
        self.assertEqual(out[4]["result"], {"ready": True})
        self.assertTrue(out[5]["result"]["compiled"])
        self.assertEqual(compiler.call_count, 1)
        self.assertEqual(compiler.return_value.select.call_args.args[0], TASK)
        compiler.return_value.prime_task.assert_called_once()
        compiler.return_value.check.assert_called_once()
        compiler.return_value.close.assert_called_once()
