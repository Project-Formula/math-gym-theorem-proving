"""Pin a read-only public/verification overlay on a locally cached evaluation image."""

import json
import re
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from harness.lean_tasks.evaluation import (
    ROOT,
    SPEC,
    file_sha,
    prepare,
    read,
    valid_task_id,
)
from harness.lean_tasks.grade import load_task
from harness.lean_tasks.source import write_json

from . import pilot
from .answers import digest
from .baselines import snapshot

SOLVE = ROOT / "protocols/open-8h-v6"
REVIEW = ROOT / "protocols/open-review-v4"


def research_prompts():
    """Keep the scoring block identical without giving solvers judge-only directives."""
    solver = (SOLVE / "system-prompt.txt").read_text()
    judge = (REVIEW / "system.zh.txt").read_text()
    # open-review-v4 encloses its rubric between the role and output instructions.
    rubric = "\n".join(judge.splitlines()[1:-1])
    if not rubric or not solver.rstrip().endswith(rubric):
        raise ValueError("Solver and judge rubrics differ")
    return solver, judge


def suite_rows(name, tasks=()):
    if name == pilot.SUITE:
        if tasks:
            raise ValueError("The pilot has one fixed task")
        return [pilot.packet()[0]]
    if name not in ("solved-15-v1", "open-10-v1"):
        raise ValueError("Unknown suite")
    idx = read(ROOT / "suites" / (name + ".json"))
    if idx["id"] != name:
        raise ValueError("Suite mismatch")
    if name == "solved-15-v1":
        manifest = ROOT / "tasks/manifest.json"
        if file_sha(manifest) != idx["manifest"]["sha256"]:
            raise ValueError("Solved manifest changed")
        rows = read(manifest)["tasks"]
        if not tasks:
            raise ValueError("Select explicit solved calibration tasks")
    else:
        rows = idx["tasks"]
        if idx["stage"] != "frozen" or len(rows) != 10 or tasks:
            raise ValueError("Open suite needs 10 frozen tasks. No partial official runs.")
        for row in rows:
            date.fromisoformat(row["checked_at"])
            if (
                row["status_at_freeze"] != "open"
                or len(set(row["reviewers"])) < 2
                or not row["source"]
                or not re.fullmatch("[0-9a-f]{64}", row["review_sha256"])
            ):
                raise ValueError("Missing open problem provenance")
    by_id = {row["id"]: row for row in rows}
    selected = tasks or list(by_id)
    if (
        len(by_id) != len(rows)
        or len(selected) != len(set(selected))
        or not set(selected) <= by_id.keys()
    ):
        raise ValueError("Unknown or duplicate task")
    result = []
    for task in selected:
        row = by_id[task]
        if not valid_task_id(task) or any(
            row[k] != f"tasks/{k}/{task}" for k in ("public", "private")
        ):
            raise ValueError("Unexpected packet path")
        meta, _private, fixed = load_task(ROOT / row["public"])
        if (
            meta["id"] != task
            or row["task_sha256"] != fixed["public_task_sha256"]
            or fixed["id"] != task
            or meta["toolchain"] != read(SOLVE / "protocol.json")["environment"]["lean_toolchain"]
        ):
            raise ValueError("Unbound specification")
        result.append(row)
    return result


def hashes(base):
    return {str(p.relative_to(base)): file_sha(p) for p in sorted(base.rglob("*")) if p.is_file()}


def prepare_release(dest, suite, tasks, dependencies, toolchain, image):
    rows = suite_rows(suite, tasks)
    baseline_hash = digest(snapshot(suite, rows))
    # Inspect never pulls an image. Require the benchmark's public offline base.
    info = json.loads(subprocess.check_output(["docker", "image", "inspect", image]))[0]
    if (
        info["Config"]["Entrypoint"] != ["python3", "-m", "harness.lean_tasks.eval_worker"]
        or info["Config"].get("Volumes")
        or info["Os"] != "linux"
        or info["Architecture"] != "amd64"
    ):
        raise ValueError("Not a compatible cached image")
    with tempfile.TemporaryDirectory() as temp:
        spec = Path(temp)
        shutil.copyfile(SPEC / "Dockerfile", spec / "Dockerfile")
        solver = research_prompts()[0]
        protocol = read(SOLVE / "protocol.json")
        if suite == pilot.SUITE:
            solver = pilot.configure(protocol, solver)
        (spec / "system-prompt.txt").write_text(solver)
        protocol.update(task_count=len(rows), suite=suite)
        write_json(spec / "protocol.json", protocol)
        with tempfile.TemporaryDirectory() as staging:
            task_root = ROOT
            if suite == pilot.SUITE:
                task_root = Path(staging)
                if pilot.packet(task_root)[0] != rows[0]:
                    raise ValueError("Pilot packet changed")
            dep = prepare(
                dest,
                dependencies,
                toolchain,
                manifest={"tasks": rows},
                spec=spec,
                task_root=task_root,
            )
    dep.update(research_overlay={}, suite=suite, tasks=rows, baselines_sha256=baseline_hash)
    for role in ("public", "judge"):
        dep["images"][role] = {"id": info["Id"], "tag": image}
        dep["research_overlay"][role] = hashes(dest / role)
    write_json(dest / "deployment.json", dep)
    return dep


def mounts(dep, role):
    context = Path(dep["contexts"]) / role
    if hashes(context) != dep["research_overlay"][role] or any(
        p.is_symlink() for p in context.rglob("*")
    ):
        raise ValueError("Release overlay changed")
    if role == "public" and (context / "data/private").exists():
        raise ValueError("Private material in public context")
    paths = [
        ("protocol", "eval"),
        ("harness", "harness"),
        ("data", "tasks"),
        ("release.json", "release.json"),
    ]
    return context / "protocol/protocol.json", [
        (context / a, "/opt/math-gym/" + b, True) for a, b in paths
    ]


def research_problem(row):
    """Keep mathematical content and target lines. Omit obsolete award text and provider links."""
    from harness.peer_review.prepare import load_task as load_public

    if row.get("pilot") == pilot.SUITE:
        fixed, problem, _, _ = pilot.packet()
        if row != fixed:
            raise ValueError("Pilot packet changed")
        return problem
    is_open = row.get("status_at_freeze") == "open"
    _, problem = load_public(row, full_problem=is_open)
    if is_open:
        return problem
    text = problem["problem"]
    # The solved calibration packets predate partial credit. Do not send their
    # old binary scoring sentences as part of the research instructions.
    text = re.sub(r"[^。\n；]*100\s*分[^。\n]*。", "", text)
    text = text.replace("难度尚未通过模型试跑校准。", "")
    # Remove just the named source link in this public packet. Original packet
    # remains byte-for-byte frozen. Candidate text is NEVER rewritten here.
    if row["id"] == "combinatorics/expectation-threshold-equivalence":
        text = re.sub(
            r"原始研究证明见 \[OpenAI 的固定版本论文\]\(https://github\.com/openai/math/[^)]+\)。",
            "",
            text,
        )
    problem["problem"] = text.strip().removesuffix("；")
    return problem
