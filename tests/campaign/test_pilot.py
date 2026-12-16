"""Isolated pilot controls. Never call a provider or run a container."""

import json
import tempfile
from pathlib import Path
from unittest import TestCase

from harness.campaign import pilot
from harness.campaign.baselines import snapshot
from harness.campaign.release import (
    SOLVE,
    research_problem,
    research_prompts,
    suite_rows,
)
from harness.campaign.state import Ledger
from harness.lean_tasks.grade import load_task
from harness.providers.router import check_profiles


class PilotTests(TestCase):
    def test_packet_and_protocol_are_separate(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        row, body, _, _ = pilot.packet(root)
        self.assertEqual([row], suite_rows(pilot.SUITE))
        with self.assertRaises(ValueError):
            suite_rows(pilot.SUITE, [pilot.TASK])
        self.assertEqual(body, research_problem(row))
        meta, private, fixed = load_task(root / row["public"], suite=root / "tasks")
        self.assertEqual(meta["target"], "Task.lonely_runner")
        self.assertEqual(fixed["expected_target"], "Expected.lonely_runner")
        src = (root / row["public"] / "Task.lean").read_text()
        self.assertEqual(
            src.replace("namespace Task", "namespace Expected").replace("end Task", "end Expected"),
            (private / "Expected.lean").read_text(),
        )
        self.assertNotIn("baseline", body)
        self.assertTrue(snapshot(pilot.SUITE, [row])[pilot.TASK]["entries"])
        original = json.loads((SOLVE / "protocol.json").read_text())
        self.assertEqual(original["limits"]["active_seconds"], 28800)
        solver, judge = research_prompts()
        self.assertIn("30 分钟", pilot.configure(original, solver))
        self.assertEqual(original["limits"]["active_seconds"], 1800)
        self.assertEqual(judge, research_prompts()[1])

    def test_single_route_only_in_official_deepseek_pilot(self):
        profile = {
            "provider": "openai_chat",
            "model": "deepseek-v4-pro",
            "base_url": "https://api.deepseek.com",
            "model_revision": "test",
            "contributor": "test",
            "api_key_env": "TEST_KEY",
        }
        config = {
            "deepseek": {"route": "official", "profile": profile, "max_request_micros": 600000}
        }
        check_profiles(config, pilot=True)
        with self.assertRaises(ValueError):
            check_profiles(config)
        profile["base_url"] = "https://example.org"
        with self.assertRaises(ValueError):
            check_profiles(config, pilot=True)

    def test_reserve_before_dispatch_and_settle_from_receipt(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        plan = {
            "protocol": {"pilot_cost": {"input": 2, "output": 4}, "limits": {}},
            "ceilings": {"deepseek": 600000},
            "budget_micros": 600000,
        }
        db = Ledger(root, plan, create=True)
        self.addCleanup(db.close)

        def fake(*args):
            self.assertEqual(db.export()["reserved_micros"], 600000)
            return {"usage": {"prompt_tokens": 10, "completion_tokens": 3}}

        for _ in range(2):
            db.request("test", "deepseek", {}, 10, fake, 1)
            self.assertEqual(db.export()["reserved_micros"], 32)
            self.assertEqual(db.export()["requests"], 1)

    def test_http_status_is_auditable_and_secret_free(self):
        from urllib.error import HTTPError

        from harness.campaign.state import Pending

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        plan = {"protocol": {"limits": {}}, "ceilings": {"deepseek": 10}, "budget_micros": 100}
        db = Ledger(root, plan, create=True)
        self.addCleanup(db.close)

        def failure(*args):
            raise HTTPError("https://example.org", 401, "private-string", {}, None)

        with self.assertRaises(HTTPError) as caught:
            db.request("test", "deepseek", {}, 20, failure, 2)
        caught.exception.close()
        unresolved = db.export()["unresolved"]
        self.assertEqual(unresolved[0]["error"]["http_status"], 401)
        self.assertNotIn("private-string", json.dumps(unresolved))
        with self.assertRaises(Pending):
            db.request("test", "deepseek", {}, 20, failure, 2)

    def test_one_real_slot_without_ranking_or_extra_reviews(self):
        from harness.campaign import campaign, demo
        from harness.campaign.report import compute
        from harness.campaign.review import jobs, judge
        from harness.campaign.solve import solve
        from harness.campaign.state import inspect

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        plan = campaign.create(root / "seed", demo_tasks=["combinatorics/chowla-residue-sumsets"])
        plan.update(actors=["deepseek"], tasks=suite_rows(pilot.SUITE))
        plan["baselines"] = snapshot(pilot.SUITE, plan["tasks"])
        plan["review"].update(repetitions=1, max_attempts=1)
        plan["review"]["reporting"]["rollup"] = "single_review"
        path = root / "single"
        path.mkdir()
        (path / "plan.lock.json").write_text(json.dumps(plan))
        db = Ledger(path, plan, create=True)
        self.addCleanup(db.close)
        solve(db, plan["tasks"][0], "deepseek", demo.fixture, 10, demo.Session)
        inventory = campaign.verify(db, None)
        matrix = jobs(plan, inventory)
        self.assertEqual(len(matrix), 1)
        self.assertEqual(inspect(path)["review_slots"], 1)
        self.assertFalse(compute(db, inventory)["complete"])
        first = judge(db, matrix[0], demo.fixture, 10, False)
        self.assertEqual(first["status"], "valid")
        self.assertEqual(judge(db, matrix[0], None, 10, True), first)
        report = campaign.publish(db, inventory)
        self.assertTrue(report["complete"])
        table = report["judges"]["deepseek"]
        self.assertFalse(table["mean_rank"])
        self.assertEqual(table["cells"][0]["scores"], [[2, 2, 2, 2]])
        self.assertEqual(table["cells"][0]["publication"], "reject")
        self.assertNotIn("三轮", (path / "reports/report.md").read_text())

    def test_lost_solver_response_stays_charged_and_nonreplayable(self):
        from harness.campaign.state import Pending
        from scripts.retire_pilot_turn import retire

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        plan = {
            "actors": ["deepseek"],
            "protocol": {"suite": pilot.SUITE, "limits": {}},
            "ceilings": {"deepseek": 600000},
            "budget_micros": 1000000,
        }
        db = Ledger(root, plan, create=True)
        self.addCleanup(db.close)
        key = f"solve/{pilot.TASK}/deepseek/a01"
        k = key + "/3"
        (root / "STOP").touch()
        db.put(
            key,
            {
                "status": "paused",
                "turn": 2,
                "pending_calls": [],
                "history": [],
                "paused_at": (root / "STOP").stat().st_mtime,
                "provider_seconds": 100,
            },
        )
        with db.db:
            db.db.execute(
                "INSERT INTO calls VALUES(?, 'deepseek',600000, 'fingerprint','started',NULL)", (k,)
            )
        db.put("dispatch_error/" + k, {"status": "unresolved", "type": "TimeoutError"})
        with self.assertRaises(ValueError):
            retire(db, "fingerprint")
        db.put("dispatch_error/" + k, {"status": "unresolved", "type": "IncompleteRead"})
        with self.assertRaises(ValueError):
            retire(db, "wrong")
        backup = retire(db, "fingerprint")
        self.assertTrue(backup.exists())
        self.assertTrue((root / "STOP").is_file())
        self.assertEqual(db.export()["reserved_micros"], 600000)
        self.assertEqual(db.known(k), ("lost",))
        self.assertEqual(db.get(key)["turn"], 3)
        self.assertEqual(db.get(key)["provider_seconds"], 100)
        with self.assertRaises(Pending):
            db.request(k, "deepseek", {}, 100, None, 4)
        with self.assertRaises(ValueError):
            retire(db, "fingerprint")
