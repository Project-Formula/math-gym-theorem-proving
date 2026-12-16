import json
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from harness.campaign import campaign, demo
from harness.campaign.answers import Archive, digest, simple
from harness.campaign.release import suite_rows
from harness.campaign.report import publication_result
from harness.campaign.review import jobs, packet, validate_review
from harness.campaign.state import Paused, Pending
from harness.providers.router import Router

TASK = "combinatorics/chowla-residue-sumsets"
GOOD = "import Foundation\ntheorem Local.passOne : True := by trivial"
BAD = "import Foundation\ntheorem Local.missing : False := by sorry"


class ResearchTests(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "demo"
        self.plan = campaign.create(self.root, demo_tasks=[TASK])

    def test_open_is_draft(self):
        with self.assertRaises(ValueError):
            suite_rows("open-10-v1")
        with self.assertRaises(ValueError):
            suite_rows("solved-15-v1", [])
        with self.assertRaises(ValueError):
            suite_rows("solved-15-v1", [TASK, TASK])
        self.assertEqual(self.plan["protocol"]["limits"]["active_seconds"], 28800)

    def test_solver_receives_full_judge_rubric_on_every_turn(self):
        from harness.campaign.release import SOLVE
        from harness.campaign.solve import solve

        self.assertEqual(self.plan["protocol"]["id"], "open-8h-v6")
        intro, *rubric, output = self.plan["judge_prompt"].splitlines()
        expected = (SOLVE / "system-prompt.txt").read_text()
        self.assertIn("\n".join(rubric), expected)
        for label in ("I insight", "P progress", "F formal", "Q quality"):
            self.assertEqual(expected.count(label), 1)
        self.assertNotIn(intro, expected)
        self.assertNotIn(output, expected)
        received = []

        def model(actor, payload, timeout):
            received.append(payload["messages"][0])
            return demo.fixture(actor, payload, timeout)

        with campaign.opened(self.root) as db:
            for actor in self.plan["actors"]:
                solve(db, self.plan["tasks"][0], actor, model, 20, demo.Session)
        self.assertGreater(len(received), len(self.plan["actors"]))
        for message in received:
            self.assertEqual(message, {"role": "system", "content": expected})

    def test_solver_rejects_outdated_rubric(self):
        from harness.campaign.release import SOLVE, research_prompts

        fixture = self.root / "stale"
        fixture.mkdir()
        original = (SOLVE / "system-prompt.txt").read_text()
        (fixture / "system-prompt.txt").write_text(original.replace("I insight", "I changed"))
        with (
            patch("harness.campaign.release.SOLVE", fixture),
            self.assertRaisesRegex(ValueError, "rubrics differ"),
        ):
            research_prompts()

    def test_snapshot_priority(self):
        store = Archive(self.root / "answer", 16000)
        store.save("check", 1, simple(GOOD))
        self.assertIsNone(store.save("check", 2, simple("import Foundation\n#check Nat.add")))
        self.assertEqual(store.select()["sequence"], 1)
        store.save("saved", 3, simple(GOOD))
        store.save("saved", 4, simple(BAD))
        store.save("check", 5, simple(GOOD))
        self.assertEqual(store.select()["bundle"], simple(BAD))
        store.save("submitted", 6, simple(GOOD))
        self.assertEqual(store.select()["sequence"], 6)
        with self.assertRaises(ValueError):
            store.save("saved", 7, simple(GOOD))
        (store.path / "submitted/000006/Task.lean").write_text(BAD)
        with self.assertRaises(ValueError):
            store.select()

    def test_publication_majority_split_and_abstention(self):
        a = {"verdict": "weak_accept", "confidence": 1}
        b = {"verdict": "weak_reject", "confidence": 5}
        c = {"verdict": "unable_to_assess", "confidence": 1}
        self.assertEqual(publication_result([a, a, b]), "weak_accept")
        self.assertEqual(publication_result([b, c, c]), "unable_to_assess")
        self.assertEqual(publication_result([a, b, c]), "split")
        self.assertEqual(publication_result([a, a, None]), "pending")
        self.assertEqual(publication_result([a, a]), "pending")

    def test_publication_schema_and_evidence(self):
        b = simple(GOOD)
        pkt = packet(self.plan["tasks"][0], b, demo.offline_audit([(TASK, b)])[0])
        r = json.loads(
            demo.fixture("gpt", {"messages": [{}, {"content": ""}]}, 1)["message"]["content"]
        )
        original = r.pop("recommendation")
        with self.assertRaises(ValueError):
            validate_review(json.dumps(r), pkt)
        bands = self.plan["review"]["reporting"]["verdicts"]
        self.assertEqual(len(set(bands)), 6)
        for verdict in bands:
            r["recommendation"] = dict(original, verdict=verdict)
            self.assertEqual(validate_review(json.dumps(r), pkt), r)
        for invalid in [
            {"verdict": "maybe"},
            {"reason": " "},
            {"evidence": ["C99"]},
            {"evidence": ["T1"]},
            {"verdict": "unable_to_assess"},
            *({"confidence": value} for value in [0, 6, True, 1.0]),
        ]:
            r["recommendation"] = dict(original, **invalid)
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_review(json.dumps(r), pkt)
        r["recommendation"] = dict(original, verdict="unable_to_assess")
        r["uncertainty"] = ["Independent novelty cannot be established"]
        self.assertEqual(validate_review(json.dumps(r), pkt), r)

    def test_simulation_replay_no_network(self):
        with (
            patch("socket.socket.connect", side_effect=AssertionError("network")),
            campaign.opened(self.root) as db,
        ):
            for i in range(2):
                for phase in ("solve", "verify", "review"):
                    campaign.execute(db, phase, limit=100, parallel=5)
                status = campaign.status(db)
                self.assertTrue(status["complete"])
                self.assertEqual(status["counts"], {"valid": 60, "no_answer": 15})
                self.assertEqual(status["requests"], 68)
                self.assertEqual(len({j[0] for j in jobs(db.plan, db.get("inventory"))}), 75)
            report = json.loads((self.root / "reports/report.json").read_text())
            for table in report["judges"].values():
                self.assertEqual(table["mean_rank"]["minimax"], 5)
                self.assertEqual(table["mean_rank"]["gpt"], 2.5)
                zeros = [c for c in table["cells"] if "fixed_scores" in c]
                self.assertEqual(len(zeros), 1)
                self.assertNotIn("scores", zeros[0])
                self.assertEqual(zeros[0]["fixed_scores"], [0] * 4)
                self.assertEqual(zeros[0]["publication"], "no_answer")
                self.assertNotIn("recommendations", zeros[0])
                self.assertEqual(table["publication_counts"]["minimax"]["no_answer"], 1)
                self.assertEqual(table["publication_counts"]["minimax"]["reject"], 0)
                self.assertEqual(table["publication_counts"]["gpt"]["reject"], 1)
                self.assertEqual(
                    table["dimension_mean_rank"]["gpt"], dict.fromkeys(report["criteria"], 2.5)
                )
            self.assertEqual(len(report["comparisons"]), 6)
            self.assertEqual(status["reserved_micros"], 0)
            for path in (self.root / "blind").glob("*.json"):
                data = path.read_text()
                self.assertNotIn("author", data)
                self.assertNotIn("model_id", data)
                self.assertNotIn("judge", data)

    def test_pause_preserves_budget_and_concurrent_request_cap(self):
        with campaign.opened(self.root) as db:
            with self.assertRaises(Paused):
                campaign.execute(db, "solve", parallel=5, limit=2)
            self.assertEqual(db.export()["requests"], 2)
            start_times = {
                k: json.loads(v)["started_at"]
                for k, v in db.db.execute("SELECT k,v FROM records WHERE k LIKE 'solve/%'")
            }
            with self.assertRaises(ValueError):
                campaign.execute(db, "verify")
            campaign.execute(db, "solve", limit=9, parallel=5)
            self.assertEqual(db.export()["requests"], 8)
            for key, started_at in start_times.items():
                self.assertEqual(db.get(key)["started_at"], started_at)

    def test_pending_claim_is_never_repeated(self):
        with campaign.opened(self.root) as db:
            with self.assertRaises(TimeoutError):
                db.request("x", "gpt", {}, 4, lambda *a: (_ for _ in ()).throw(TimeoutError()), 2)
            with self.assertRaises(Pending):
                db.request("x", "gpt", {}, 4, None, 2)
            with self.assertRaises(ValueError):
                db.reconcile("x", {})
            db.reconcile(
                "x",
                {
                    "reference": "offline fixture",
                    "outcome": "confirmed_not_executed",
                    "request_digest": digest({}),
                },
            )
            db.request("x", "gpt", {"tools": [], "messages": []}, 1, demo.fixture, 2)
            with self.assertRaises(ValueError):
                db.reconcile("x", {})
            self.assertEqual(db.export()["unresolved"], [])

    def test_stop_gate_and_provider_gate(self):
        with self.assertRaises(PermissionError):
            Router({})
        (self.root / "STOP").touch()
        with campaign.opened(self.root) as db:
            with self.assertRaises(Paused):
                campaign.execute(db, "solve", limit=100)
            self.assertEqual(db.export()["requests"], 0)
            with self.assertRaises(ValueError):
                campaign.execute(db, "review", paid=True, limit=10)

    def test_cannot_spend_past_reservation(self):
        with campaign.opened(self.root) as db:
            db.plan["ceilings"]["gpt"] = 20
            db.plan["budget_micros"] = 19
            with self.assertRaises(Paused):
                db.request("slot", "gpt", {}, 1, None, 3)
            self.assertEqual(db.export()["requests"], 0)

    def test_anonymity_and_source_binding(self):
        row = self.plan["tasks"][0]
        b = simple(GOOD)
        a = demo.offline_audit([(TASK, b)])[0]
        b["notes"] = "Gemini"
        with self.assertRaises(ValueError):
            packet(row, b, a)
        b["notes"] = ""
        b["task"] = BAD
        with self.assertRaises(ValueError):
            packet(row, b, a)

    def test_high_formal_requires_matching_file_and_trust(self):
        b = simple(BAD)
        b.update(
            progress=GOOD,
            claims=[
                {"name": "Local.passOne", "assumptions": "", "relevance": "test", "gap": "goal"}
            ],
        )
        a = demo.offline_audit([(TASK, b)])[0]
        a["progress"].update(
            compiled=True, declarations=[{"name": "Local.passOne", "trusted": True}]
        )
        pkt = packet(self.plan["tasks"][0], b, a)
        r = json.loads(
            demo.fixture("gpt", {"messages": [{}, {"content": ""}]}, 1)["message"]["content"]
        )
        r["formal"].update(score=8, evidence=["checks.local_1", "C2"])
        with self.assertRaises(ValueError):
            validate_review(json.dumps(r), pkt)
        r["formal"]["evidence"] = ["checks.local_1", "C4"]
        self.assertEqual(validate_review(json.dumps(r), pkt), r)
        pkt["checks"]["local_1"] = "fail"
        with self.assertRaises(ValueError):
            validate_review(json.dumps(r), pkt)
        r["formal"]["score"] = 0
        with self.assertRaises(ValueError):
            validate_review(json.dumps(r), pkt)

    def test_plan_tamper(self):
        path = self.root / "plan.lock.json"
        plan = json.loads(path.read_text())
        plan["seed"] += 1
        path.write_text(json.dumps(plan))
        with self.assertRaises(ValueError), campaign.opened(self.root):
            pass

    def test_incomplete_judging_never_ranks(self):
        with campaign.opened(self.root) as db:
            campaign.execute(db, "solve", limit=100)
            campaign.execute(db, "verify")
            with self.assertRaises(Paused):
                campaign.execute(db, "review", limit=1)
            result = campaign.publish(db, db.get("inventory"))
            self.assertFalse(result["complete"])
            self.assertTrue(all(not v["mean_rank"] for v in result["judges"].values()))
            for table in result["judges"].values():
                self.assertFalse(table["dimension_mean_rank"])
                self.assertEqual(table["publication_counts"]["gpt"]["pending"], 1)
            campaign.execute(db, "review", limit=59)
            self.assertTrue(campaign.status(db)["complete"])

    def test_retry_only_invalid_once(self):
        with campaign.opened(self.root) as db:
            campaign.execute(db, "solve", limit=100)
            campaign.execute(db, "verify")
            original = demo.fixture
            once = [True]

            def provider(*args):
                r = original(*args)
                if once:
                    once.pop()
                    r["message"]["content"] = "invalid JSON"
                return r

            with patch.object(demo, "fixture", provider):
                campaign.execute(db, "review", limit=100)
            self.assertEqual(campaign.status(db)["counts"]["invalid"], 1)
            campaign.execute(db, "review", limit=100)
            self.assertEqual(db.export()["requests"], 68)
            campaign.execute(db, "review", limit=1, retry=True)
            self.assertEqual(db.export()["requests"], 69)
            self.assertTrue(campaign.status(db)["complete"])

    def test_read_progress_while_locked(self):
        from harness.campaign.state import inspect

        with campaign.opened(self.root) as db:
            campaign.execute(db, "solve", limit=100)
            self.assertEqual(inspect(self.root)["no_answer_slots"], 15)
            with self.assertRaises(BlockingIOError), campaign.opened(self.root):
                pass

    def test_tool_check_never_replaces_saved_result(self):
        from harness.campaign.solve import solve

        messages = [("save_progress", simple(GOOD)), ("check_lean", {"code": BAD})]

        def model(actor, payload, timeout):
            reply = demo.fixture("minimax", payload, timeout)
            if messages:
                name, args = messages.pop(0)
                reply["message"]["tool_calls"] = [
                    {"id": "a", "function": {"name": name, "arguments": json.dumps(args)}}
                ]
            return reply

        with campaign.opened(self.root) as db:
            state = solve(db, self.plan["tasks"][0], "gpt", model, 5, demo.Session)
            self.assertEqual(state["choice"]["sha256"], digest(simple(GOOD)))
            self.assertEqual(state["choice"]["status"], "saved")
            self.assertEqual(state["tools"], 2)

    def test_all_solved_calibration_packets_fit_blind_filter(self):
        from harness.campaign.release import ROOT, read

        b = simple(GOOD)
        for row in read(ROOT / "tasks/manifest.json")["tasks"]:
            pkt = packet(row, b, demo.offline_audit([(row["id"], b)])[0])
            self.assertTrue(pkt["target"])
            self.assertNotIn("OpenAI", pkt["problem"])
            self.assertNotRegex(pkt["problem"], r"100\s*分")
