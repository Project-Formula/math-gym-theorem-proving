"""Isolated, explicitly non-ranking DeepSeek smoke test of one unfrozen candidate."""

import re

from harness.lean_tasks.evaluation import ROOT, read
from harness.lean_tasks.source import sha
from harness.peer_review.prepare import lines, read_checked

from .answers import atomic, encode

SUITE = "pilot-lonely-runner-30m"
TASK = "optimization/lonely-runner"
REFERENCE = "open-10-v1"


def packet(directory=None):
    """Generate the two views from the exact candidate body, without editing either suite."""
    base = ROOT / "research/baselines" / REFERENCE
    index = read(base / "manifest.json")
    (card,) = [c for c in index["tasks"] if c["id"] == TASK]
    src = ROOT / "research/candidates" / TASK
    problem = read_checked(src / "PROBLEM.md", card["problem_sha256"])
    statement = read_checked(src / "Statement.lean", card["statement_sha256"])
    match = re.fullmatch(
        r"import Mathlib\s+namespace OpenCandidates\.LonelyRunner\s+"
        r"def statement : Prop :=\s*(.*?)\s+end OpenCandidates\.LonelyRunner\s*",
        statement,
        re.DOTALL,
    )
    if not match or card["target"] != "OpenCandidates.LonelyRunner.statement":
        raise ValueError("Unexpected pilot statement")

    def template(scope):
        return (
            "import Foundation\n\nnamespace "
            + scope
            + "\n\ntheorem lonely_runner :\n  "
            + match[1]
            + " := by\n  sorry\n\nend "
            + scope
            + "\n"
        )

    common = ROOT / "tasks/public/combinatorics/chowla-residue-sumsets"
    files = {f: (common / f).read_text() for f in ("lake-manifest.json", "lean-toolchain")}
    files.update(
        {
            "Foundation.lean": "import Mathlib\n",
            "PROBLEM.md": problem,
            "Task.lean": template("Task"),
        }
    )
    meta = {
        "schema": "lean-core-task/v1",
        "id": TASK,
        "target": "Task.lonely_runner",
        "submission": "Task.lean",
        "toolchain": files["lean-toolchain"].strip(),
        "files_sha256": {k: sha(v.encode()) for k, v in files.items()},
    }
    files["task.json"] = encode(meta)
    row = {
        "id": TASK,
        "pilot": SUITE,
        "status_at_freeze": "open",
        "public": "tasks/public/" + TASK,
        "private": "tasks/private/" + TASK,
        "task_sha256": sha(files["task.json"].encode()),
    }
    if directory is not None:
        for name, text in files.items():
            atomic(directory / row["public"] / name, text)
        expected = template("Expected")
        atomic(directory / row["private"] / "Expected.lean", expected)
        atomic(
            directory / row["private"] / "package.json",
            {
                "id": TASK,
                "expected_target": "Expected.lonely_runner",
                "public_task_sha256": row["task_sha256"],
                "expected_sha256": sha(expected.encode()),
            },
        )
    public = {
        "problem": problem.strip(),
        "foundation": files["Foundation.lean"],
        "target": lines("T", files["Task.lean"]),
    }
    return row, public, card, index["as_of"]


def configure(protocol, solver):
    protocol["id"] = "pilot-30m-v6"
    # USD per million, upper estimate using peak uncached rates, rounded up.
    protocol["pilot_cost"] = {"input": 2, "output": 4, "currency": "USD"}
    protocol["limits"].update(active_seconds=1800, final_answer_reserved_seconds=240)
    return solver.replace("最多 8 小时", "最多 30 分钟")
