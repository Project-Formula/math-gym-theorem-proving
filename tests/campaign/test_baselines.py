"""Exercise all ten real baseline cards using temporary public stubs and fake responses."""

import json
import shutil
import tempfile
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from harness.campaign import baselines, campaign, demo
from harness.campaign.answers import digest, encode, simple
from harness.campaign.release import ROOT, file_sha, read
from harness.campaign.review import jobs, judge, packet, validate_review
from harness.campaign.solve import solve
from harness.campaign.state import Ledger

SUITE = "open-10-v1"
SOLVED = "combinatorics/chowla-residue-sumsets"


class BaselineTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.base = self.root / "research/baselines" / SUITE
        shutil.copytree(ROOT / "research/baselines" / SUITE, self.base)
        index = read(self.base / "manifest.json")
        rows = []
        for card in index["tasks"]:
            task = card["id"]
            src = ROOT / "research/candidates" / task
            draft = self.root / "research/candidates" / task
            draft.mkdir(parents=True)
            shutil.copyfile(src / "Statement.lean", draft / "Statement.lean")
            folder = self.root / "tasks/public" / task
            folder.mkdir(parents=True)
            shutil.copyfile(src / "PROBLEM.md", folder / "PROBLEM.md")
            (folder / "Task.lean").write_text("theorem Task.fixture : True := by sorry")
            (folder / "Foundation.lean").write_text("import Mathlib")
            public = {
                "target": "Task.fixture",
                "files_sha256": {f.name: file_sha(f) for f in folder.iterdir()},
            }
            (folder / "task.json").write_text(encode(public))
            rows.append(
                {
                    "id": task,
                    "public": f"tasks/public/{task}",
                    "status_at_freeze": "open",
                    "task_sha256": file_sha(folder / "task.json"),
                }
            )
        self.rows = rows
        self.enterContext(patch("harness.campaign.baselines.ROOT", self.root))
        self.enterContext(patch("harness.peer_review.prepare.ROOT", self.root))
        self.cards = baselines.snapshot(SUITE, rows)

    def test_all_cards_only_reach_judges_and_remain_frozen(self):
        # Use a demo ledger. No real suite modifications, Docker, adapters or live API.
        plan = campaign.create(self.root / "demo", demo_tasks=[SOLVED])
        self.assertEqual(plan["baselines"], {})
        self.assertEqual(plan["review"]["id"], "open-review-v4")
        plan.update(tasks=self.rows, baselines=self.cards)
        plan["protocol"].update(suite=SUITE, task_count=len(self.rows))
        folder = self.root / "simulation"
        folder.mkdir()
        db = Ledger(folder, plan, create=True)
        self.addCleanup(db.close)
        for row in self.rows:

            def solver(actor, request, timeout, row=row):
                problem = json.loads(request["messages"][1]["content"])
                self.assertIn("## Question", problem["problem"])
                self.assertNotIn("baseline", problem)
                self.assertNotIn("card_sha256", encode(request))
                for item in self.cards[row["id"]]["entries"]:
                    self.assertNotIn(item["text"], encode(request))
                # Force a synthetic submission in every slot, including the demo abstainer.
                return demo.fixture("gpt", request, timeout)

            for actor in plan["actors"]:
                solve(db, row, actor, solver, 1000, demo.Session)
        # The frozen plan, not the live file, is the source during verification and review.
        (self.base / "uniform-three-sat.md").write_text("unexpected change")
        inventory = campaign.verify(db, None)
        matrix = jobs(plan, inventory)
        self.assertEqual(len(matrix), 750)
        # The packet ID may be internally consistent and still belong to a different task.
        key, identity = matrix[0]
        wrong = next(i["packet"] for i in inventory if i["task"] != identity["task"])
        spy = Mock()
        with self.assertRaisesRegex(ValueError, "frozen task baseline"):
            judge(db, (key, dict(identity, packet=wrong)), spy, 1000, False)
        spy.assert_not_called()
        for job in matrix:

            def reviewer(actor, request, timeout, task=job[1]["task"]):
                body = json.loads(request["messages"][1]["content"])
                self.assertEqual(body["baseline"], self.cards[task])
                self.assertIn("## Question", body["problem"])
                self.assertNotRegex(
                    encode(body["baseline"]), r"https?://|下次复核|基线总表|candidates/"
                )
                return demo.fixture(actor, request, timeout)

            result = judge(db, job, reviewer, 1000, False)
            self.assertEqual(result["status"], "valid")
        report = campaign.publish(db, inventory)
        self.assertEqual(report["counts"], {"valid": 750})
        self.assertEqual(report["reporting"]["mode"], "C")
        for table in report["judges"].values():
            self.assertEqual(len(table["publication_counts"]), 5)
            for counts in table["publication_counts"].values():
                self.assertEqual(sum(counts.values()), 10)
                self.assertEqual(counts["reject"], 10)
            for cell in table["cells"]:
                self.assertEqual(len(cell["recommendations"]), 3)
        self.assertIn("发表建议汇总", (folder / "reports/report.md").read_text())
        for c in (c for j in report["judges"].values() for c in j["cells"]):
            self.assertEqual([a["relation"] for a in c["assessments"]], ["weaker"] * 3)
            self.assertEqual(c["median"], [2] * 4)
        self.assertIn("弱于 / 弱于 / 弱于", (folder / "reports/report.md").read_text())
        self.assertTrue(report["complete"])

    def test_fail_closed_on_missing_duplicate_stale_or_swapped_card(self):
        for rows in [self.rows[:-1], self.rows[:-1] + self.rows[:1]]:
            with self.assertRaises(ValueError):
                baselines.snapshot(SUITE, rows)
        card = self.base / "uniform-three-sat.md"
        original = card.read_bytes()
        card.write_bytes((self.base / "seven-cycle-capacity.md").read_bytes())
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            baselines.snapshot(SUITE, self.rows)
        card.write_bytes(original)
        (self.root / self.rows[0]["public"] / "PROBLEM.md").write_text("other question")
        with self.assertRaisesRegex(ValueError, "task mismatch"):
            baselines.snapshot(SUITE, self.rows)

    def test_release_digest_changes_and_full_matrix_reuses_each_packet(self):
        rows = list(reversed(self.rows))
        self.assertEqual(baselines.snapshot(SUITE, rows), self.cards)
        actors = ["gpt", "gemini", "deepseek", "kimi", "minimax"]
        plan = {
            "actors": actors,
            "baselines": self.cards,
            "seed": 123,
            "review": {"repetitions": 3},
        }
        inventory = [
            {"task": r["id"], "author": a, "packet": digest([r["id"], a])}
            for r in rows
            for a in actors
        ]
        matrix = jobs(plan, inventory)
        self.assertEqual(len(matrix), 750)
        for entry in inventory:
            self.assertEqual(
                {
                    (job["judge"], job["repeat"])
                    for _, job in matrix
                    if job["packet"] == entry["packet"]
                },
                {(actor, i) for actor in actors for i in range(1, 4)},
            )
        index = self.base / "manifest.json"
        data = read(index)
        data["as_of"] = "2026-12-15"
        index.write_text(encode(data))
        updated = baselines.snapshot(SUITE, rows)
        self.assertNotEqual(digest(self.cards), digest(updated))
        self.assertTrue(
            {k for k, _ in matrix}.isdisjoint(
                {k for k, _ in jobs(dict(plan, baselines=updated), inventory)}
            )
        )

    def test_filter_and_missing_baseline(self):
        for s in ["", "- **test** Gemini", "- **a** [local](../path)", "- **a** https://test.com"]:
            with self.assertRaises(ValueError):
                baselines.known_results("\n## 已知结果与参照\n" + s + "\n## 如何比较答卷\n")
        b = simple("theorem Task.fixture : True := by trivial")
        with self.assertRaisesRegex(ValueError, "needs a frozen baseline"):
            packet(self.rows[0], b, demo.offline_audit([("test", b)])[0])

    def test_comparison_requires_evidence_and_consistent_claims(self):
        row = self.rows[0]
        b = simple("import Foundation\ntheorem Task.fixture : True := by trivial")
        body = packet(row, b, demo.offline_audit([("test", b)])[0], baseline=self.cards[row["id"]])
        response = demo.fixture("gpt", {"messages": [{}, {"content": encode(body)}]}, 1)
        valid = json.loads(response["message"]["content"])
        self.assertEqual(validate_review(encode(valid), body), valid)
        for changes in [
            {"comparison": {"relation": "not_provided"}},
            {"comparison": {"relation": "uncertain"}},
            {"comparison": {"kind": "complete"}},
            {"progress": {"score": 10}},
            {"progress": {"evidence": ["C2"]}},
            {"progress": {"evidence": ["B1"]}},
            {"progress": {"evidence": ["C1", "B999"]}},
            {"insight": {"evidence": ["C1", "B999"]}},
            {"gap": {"kind": "none"}},
        ]:
            r = deepcopy(valid)
            for k, v in changes.items():
                r[k].update(v)
            with self.subTest(change=changes), self.assertRaises(ValueError):
                validate_review(encode(r), body)
        valid["comparison"]["relation"] = "uncertain"
        valid["uncertainty"] = ["The records have different scopes."]
        validate_review(encode(valid), body)
        valid["progress"]["score"] = 10
        valid["comparison"]["kind"] = "complete"
        valid["gap"]["kind"] = "local"
        validate_review(encode(valid), body)
        del body["baseline"]
        with self.assertRaises(ValueError):
            validate_review(encode(valid), body)
        valid["comparison"]["relation"] = "not_provided"
        with self.assertRaises(ValueError):
            validate_review(encode(valid), body)
