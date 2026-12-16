import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from harness.peer_review.prepare import HERE, ROOT, checks, diagnostics, digest, encode, prepare
from harness.peer_review.report import collect, complete, markdown, report, summarize
from harness.peer_review.run import assess, execute, freeze, history, save
from harness.peer_review.validate import CRITERIA, CURRENT, LEGACY, SCHEMAS, validate


def output(score=7):
    result = dict(obstacle="难点", contribution="贡献", uncertainty=[],
                  gap=dict(kind="unknown", description="缺口", evidence=["T1"]))
    for name, n in dict(insight=score, progress=10, formal=6, quality=7).items():
        evidence = ["checks.compile"] if name == "formal" else ["C1-C2"]
        result[name] = dict(reason="理由", score=n, evidence=evidence)
    return result


def legacy_output():
    result = output(40)
    for name, score in zip(CRITERIA, (40, 30, 20, 10)):
        result[name]["score"] = score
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
        verified = dict(self.packet, checks=dict(kernel="pass", compile="pass", diagnostics=[]))
        for key in CRITERIA:
            for value in (1, 10, 0, 11, -1, 7.0, 7.5, True, "7"):
                with self.subTest(key=key, value=value):
                    data = output()
                    data[key]["score"] = value
                    data["formal"]["evidence"] = ["checks.kernel", "C1"]
                    if type(value) is int and 1 <= value <= 10:
                        self.assertEqual(validate(encode(data), verified), data)
                    else:
                        with self.assertRaises(ValueError):
                            validate(encode(data), verified)
        for data in [legacy_output(), dict(output(), total=100), dict(output(), average=7)]:
            with self.assertRaises(ValueError):
                validate(encode(data), self.packet)
        with self.assertRaises(ValueError):
            validate('{"obstacle":"x",' + encode(output())[1:], self.packet)

    def test_formal_requires_matching_evidence(self):
        data = output()
        data["formal"]["score"] = 7
        verified = dict(self.packet, checks=dict(kernel="pass", compile="pass", diagnostics=[]))
        with self.assertRaisesRegex(ValueError, "unverified_formal"):
            validate(encode(data), verified)
        data["formal"]["evidence"] = ["checks.kernel"]
        with self.assertRaisesRegex(ValueError, "unverified_formal"):
            validate(encode(data), self.packet)
        self.assertEqual(validate(encode(data), verified), data)
        data["formal"]["score"] = 8
        with self.assertRaisesRegex(ValueError, "missing_formal_evidence"):
            validate(encode(data), verified)
        data["formal"]["evidence"].append("C1")
        self.assertEqual(validate(encode(data), verified), data)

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

    def test_prompt_for_new_and_frozen_runs(self):
        plan, _, system = freeze(self.base, self.config)
        self.assertEqual(system, (HERE / "judge-system.zh.txt").read_text())
        self.assertEqual(plan["system_sha256"], digest(system))
        self.assertEqual(freeze(self.base, self.config)[2], system)
        path = self.base / "plan.json"
        self.assertEqual(plan["protocol"], CURRENT)
        self.assertEqual(plan["schema_sha256"], digest(encode(SCHEMAS[CURRENT])))
        hashes = {
            1: "47316fc975d5f8435d7c31fd83525089e3bd22918e4a3572209f790c148a2381",
            2: "0e0e9939031bf988cb26d680e7f113826c99aa6a1727b50dd74b41f06244e2c3",
            3: "b3487f93cc4fe17767f0fa53788aa4ca44aa458b515523dd1de2b3a819225adc",
        }
        for version, expected in hashes.items():
            with self.subTest(version=version):
                self.assertNotEqual(plan["system_sha256"], expected)
                save(path, dict(plan, system_sha256=expected))
                with self.assertRaisesRegex(ValueError, "Frozen plan changed"):
                    freeze(self.base, self.config)
                old_plan = dict(plan, protocol=LEGACY, system_sha256=expected,
                                schema_sha256="8e0a7f585e538541ae696a098258a9542b20ae5373d6d2f44f25bdd653e4e8f8")
                save(path, old_plan)
                restored, _, legacy = freeze(self.base, self.config)
                self.assertEqual(restored, old_plan)
                self.assertEqual(legacy, (HERE / f"judge-system.v{version}.zh.txt").read_text())
                self.assertEqual(digest(legacy), expected)
                with self.assertRaisesRegex(ValueError, "Frozen plan changed"):
                    freeze(self.base, dict(self.config, seed=1))

        save(path, dict(plan, system_sha256="0" * 64))
        with self.assertRaisesRegex(ValueError, "Frozen plan changed"):
            freeze(self.base, self.config)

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
        return count, summarize(self.config, slots, p["protocol"]), counts, failed

    def snapshot(self):
        with patch("builtins.print"):
            return report(self.base)

    def test_resume_and_separate_ratings(self):
        n, tables, counts, _ = self.run_mock(success, 4)
        self.assertEqual((n, counts["valid"]), (4, 4))
        self.assertFalse(complete(self.snapshot()))
        self.assertTrue(all("criteria" not in c for t in tables.values() for c in t["cells"]))
        n, tables, counts, _ = self.run_mock(success, 144)
        self.assertEqual((n, counts["valid"]), (140, 144))
        for t in tables.values():
            self.assertNotIn("ranking", t)
            self.assertEqual(sum(c["self_review"] for c in t["cells"]), 3)
            for cell in t["cells"]:
                for key, score in zip(CRITERIA, (7, 10, 6, 7)):
                    self.assertEqual(cell["criteria"][key], dict(scores=[score]*3, median=score))
        self.assertEqual(self.run_mock(success, 144, True)[0], 0)
        summary = self.snapshot()
        self.assertTrue(complete(summary))
        self.assertNotIn('"total"', encode(summary))
        for path in (self.base / "attempts").glob("*.json"):
            self.assertNotIn("total", json.loads(path.read_text()))
        md = markdown(summary)
        self.assertEqual(md.count("**10**（10、10、10）"), 48)
        self.assertNotIn("名次", md)
        self.assertNotIn("均分", md)

    def test_display_preserves_rounds_and_median(self):
        self.config["judges"] = ["sol"]
        scores = iter([10] * 12 + [1] * 12 + [7] * 12)

        def vary(adapter, envelope):
            return success(adapter, envelope)[0], encode(output(next(scores)))

        self.run_mock(vary, 36)
        summary = self.snapshot()
        self.assertEqual(markdown(summary).count("**7**（10、1、7）"), 12)

    def test_frozen_run_still_uses_legacy_schema_and_report(self):
        plan, _, _ = freeze(self.base, self.config)
        plan.update(protocol=LEGACY, system_sha256=digest((HERE / "judge-system.v3.zh.txt").read_text()),
                    schema_sha256=digest(encode(SCHEMAS[LEGACY])))
        save(self.base / "plan.json", plan)

        def old(adapter, envelope):
            return success(adapter, envelope)[0], encode(legacy_output())

        self.assertEqual(self.run_mock(old, 144)[0], 144)
        summary = self.snapshot()
        self.assertTrue(complete(summary))
        self.assertEqual(markdown(summary).count("100.00 ± 0.00"), 48)
        self.assertEqual(self.run_mock(old, 144, True)[0], 0)

    def test_absent_answer_has_fixed_zeros_without_judge_ratings(self):
        self.mark(self.records[0], "no_answer")
        n, tables, counts, _ = self.run_mock(success, 144)
        self.assertEqual((n, counts["no_answer"]), (132, 12))
        summary = self.snapshot()
        self.assertTrue(complete(summary))
        self.assertNotIn('"total"', encode(summary))
        self.assertEqual(markdown(summary).count("| 未作答 | 0 | 0 | 0 | 0 |"), 4)
        for table in tables.values():
            absent, = [c for c in table["cells"] if "fixed_scores" in c]
            self.assertEqual(absent["fixed_scores"], dict.fromkeys(CRITERIA, 0))
            self.assertNotIn("criteria", absent)
            self.assertEqual([r["state"] for r in absent["reviews"]], ["no_answer"] * 3)
        self.assertEqual(self.run_mock(success, 144, True)[0], 0)

    def test_missing_blocks_completion(self):
        self.mark(self.records[0], "missing")
        n, tables, counts, _ = self.run_mock(success, 144)
        self.assertEqual((n, counts["missing"]), (132, 12))
        summary = self.snapshot()
        self.assertFalse(complete(summary))
        self.assertEqual(markdown(summary).count("| 缺档 | — | — | — | — |"), 4)
        self.assertNotIn("fixed_scores", encode(summary))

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
        self.assertFalse(complete(self.snapshot()))
        n, tables, counts, _ = self.run_mock(success, 144, True)
        self.assertEqual((n, counts["valid"], counts["requests"]), (8, 144, 152))
