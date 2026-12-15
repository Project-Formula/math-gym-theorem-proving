import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from harness.peer_review.prepare import HERE, ROOT, checks, diagnostics, digest, encode, prepare
from harness.peer_review.report import collect, markdown, summarize
from harness.peer_review.run import assess, execute, freeze, history, save
from harness.peer_review.validate import validate


def output(score=40):
    result = dict(obstacle="难点", contribution="贡献", uncertainty=[],
                  gap=dict(kind="unknown", description="缺口", evidence=["T1"]))
    for name, n in dict(insight=score, progress=30, formal=20, quality=10).items():
        evidence = ["checks.compile"] if name == "formal" else ["C1-C2"]
        result[name] = dict(reason="理由", score=n, evidence=evidence)
    return result


def success(_, envelope):
    meta = dict(http=200, valid_transport=True, returned=envelope["model"],
                model=envelope["model"], effort="high", max_tokens=16384, finish="stop")
    return meta, encode(output())


class TestChecks(TestCase):
    def test_map_header_and_preamble(self):
        text = "info\n/work/private/Body.lean:2:1: bad\n/work/x/SubmissionBody.lean:3:9: warn"
        rows = diagnostics("-- header\nimport A\n\nexample", text)
        self.assertEqual([d["line"] for d in rows], [None, "C4", None])
        self.assertEqual(rows[-1]["id"], "D3")
        self.assertNotIn("/work", encode(rows))

    def test_failed_compile_does_not_establish_target_mismatch(self):
        facts = {"compiled": False, "statement_matches": False}
        self.assertEqual(checks("", facts, "goal")["target_match"], "unknown")
        facts["compiled"] = True
        result = checks("", facts, "goal")
        self.assertEqual(result["target_match"], "fail")
        self.assertIsNone(result["open_goals"])
        self.assertEqual(result["kernel"], "unknown")

    def test_reject_wrong_audit(self):
        facts = dict(compiled=True, statement_matches=True, audit=dict(target=dict(declaration="other")))
        with self.assertRaises(ValueError):
            checks("", facts, "goal")


class TestResponses(TestCase):
    packet = dict(candidate=[{}, {}], target=[{}], checks=dict(compile="pass", diagnostics=[]))

    def test_strict_scores_and_keys(self):
        self.assertEqual(validate(encode(output()), self.packet), output())
        for data in [output(41), output(True), output(-1), output(0.5), dict(output(), total=100)]:
            with self.assertRaises(ValueError):
                validate(encode(data), self.packet)
        with self.assertRaises(ValueError):
            validate('{"obstacle":"x",' + encode(output())[1:], self.packet)

    def test_citations(self):
        for ref in ["C2-C1", "C1-C3", "C1-T2", "D1", "T2", "checks.missing"]:
            response = output()
            response["gap"]["evidence"] = [ref]
            with self.assertRaises(ValueError):
                validate(encode(response), self.packet)
        for name, ref in [("insight", "T1"), ("progress", "T1"), ("formal", "C1"), ("quality", "T1")]:
            response = output()
            response[name]["evidence"] = [ref]
            with self.assertRaises(ValueError):
                validate(encode(response), self.packet)

    def test_transport_and_budget(self):
        req = dict(model="a", effort="high", max_tokens=16384)
        meta, content = success(None, req)
        self.assertEqual(assess(req, meta, content, self.packet), output())
        for key, val in [("returned", "b"), ("finish", "length"), ("http", 503),
                         ("effort_echo", "low"), ("out", 16385), ("cap_echo", 15000)]:
            with self.assertRaises(ValueError):
                assess(req, {**meta, key: val}, content, self.packet)


class TestOfflinePilot(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.config = json.loads((HERE / "pilot.json").read_text())
        entries = {t["id"]: t for t in json.loads((ROOT / "tasks/manifest.json").read_text())["tasks"]}
        self.source = self.base / "source"
        self.records = []
        for task in self.config["tasks"]:
            for solver in self.config["solvers"]:
                folder = self.source / task / solver
                folder.mkdir(parents=True)
                code = "import Foundation\nexample : True := by trivial"
                (folder / "Task.lean").write_text(code)
                self.records.append(dict(task=task, solver=solver, status="draft",
                                         task_sha256=entries[task]["task_sha256"], answer_sha256=digest(code)))
        self.write_index()

    def write_index(self):
        save(self.source / "index.json", self.records)

    def mark(self, item, status):
        item.update(status=status, reason="archival review")
        item.pop("answer_sha256")
        (self.source / item["task"] / item["solver"] / "Task.lean").unlink()
        self.write_index()

    def test_frozen_complete_matrix_and_anonymity(self):
        p, packets, system = freeze(self.base, self.config)
        self.assertEqual(len(p["jobs"]), 144)
        self.assertEqual(len(set(j["id"] for j in p["jobs"])), 144)
        self.assertEqual(sum(j["judge"] == j["solver"] for j in p["jobs"]), 36)
        self.assertEqual(len(packets), 12)
        for packet in packets.values():
            self.assertEqual(set(packet), {"problem", "target", "candidate", "foundation", "checks"})
            self.assertEqual(packet["checks"]["compile"], "unknown")
            self.assertNotIn("验收与分值", packet["problem"])
        with self.assertRaises(ValueError):
            freeze(self.base, dict(self.config, seed=1))

    def test_tampering_or_leak(self):
        row = self.records[0]
        path = self.source / row["task"] / row["solver"] / "Task.lean"
        path.write_text(path.read_text() + "\n-- /Users/someone")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            prepare(self.source, self.config)
        row.update(answer_sha256=digest(path.read_text()))
        self.write_index()
        with self.assertRaisesRegex(ValueError, "identity"):
            prepare(self.source, self.config)

    def test_inventory(self):
        self.records.pop()
        self.write_index()
        with self.assertRaisesRegex(ValueError, "Inventory"):
            prepare(self.source, self.config)

    def run_mock(self, call, limit, retry=False):
        p, packets, system = freeze(self.base, self.config)
        with patch("harness.peer_review.run.request", side_effect=call) as mock, patch("builtins.print"):
            count = execute(self.base, p, packets, system, Path(__file__), limit, retry)
        self.assertEqual(mock.call_count, count)
        slots, counts, failed = collect(self.base, p, packets)
        return count, summarize(self.config, slots), counts, failed

    def test_resume_and_ties(self):
        n, tables, counts, _ = self.run_mock(success, 4)
        self.assertEqual((n, counts["valid"]), (4, 4))
        self.assertFalse(any(t["ranking"] for t in tables.values()))
        n, tables, counts, _ = self.run_mock(success, 144)
        self.assertEqual((n, counts["valid"]), (140, 144))
        for t in tables.values():
            self.assertEqual([r["rank"] for r in t["ranking"]], [1]*4)
            self.assertEqual(sum(r["self_review"] for r in t["ranking"]), 1)
            self.assertTrue(all(r["mean"] == 100 for r in t["ranking"]))
        self.assertEqual(self.run_mock(success, 144, True)[0], 0)
        md = markdown(dict(config=self.config, counts=counts, judges=tables, planned_calls=144))
        self.assertEqual(md.count("100.00 ± 0.00"), 48)

    def test_absent_skips_calls_and_counts_zero(self):
        self.mark(self.records[0], "no_answer")
        n, tables, counts, _ = self.run_mock(success, 144)
        self.assertEqual((n, counts["fixed_zero"]), (132, 12))
        for t in tables.values():
            self.assertEqual(t["ranking"][-1]["rank"], 4)
            self.assertAlmostEqual(t["ranking"][-1]["mean"], 200/3)

    def test_missing_blocks_ranking(self):
        self.mark(self.records[0], "missing")
        n, tables, counts, _ = self.run_mock(success, 144)
        self.assertEqual((n, counts["missing"]), (132, 12))
        self.assertFalse(any(t["ranking"] for t in tables.values()))

    def test_stop_and_interrupted_claim(self):
        p, _, _ = freeze(self.base, self.config)
        stop = self.base / "STOP"
        stop.touch()
        self.assertEqual(self.run_mock(success, 144)[0], 0)
        stop.unlink()
        job = p["jobs"][0]
        save(self.base / "attempts" / (job["id"]+".1.json"), dict(job=job, attempt=1, status="started"))
        n, tables, counts, _ = self.run_mock(success, 144, True)
        self.assertEqual((n, counts["started"]), (143, 1))
        self.assertEqual(len(history(self.base, job)), 1)

    def test_invalid_is_not_zero_or_automatically_retried(self):
        n, _, counts, failed = self.run_mock(lambda *_: ({"error": "timeout"}, ""), 144)
        self.assertEqual((n, counts["invalid"], len(failed)), (8, 8, 8))
        n, tables, counts, _ = self.run_mock(success, 144)
        self.assertEqual((n, counts["valid"]), (136, 136))
        self.assertFalse(any(t["ranking"] for t in tables.values()))
        n, tables, counts, _ = self.run_mock(success, 144, True)
        self.assertEqual((n, counts["valid"], counts["requests"]), (8, 144, 152))
