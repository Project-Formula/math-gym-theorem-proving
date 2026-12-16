"""Single-import, independently checked research submissions. No provider access."""

import json
import subprocess
from pathlib import Path

from harness.campaign.release import mounts
from harness.lean_tasks.evaluation import docker_command
from harness.lean_tasks.grade import source_policy
from harness.lean_tasks.source import sha, split_header, write_json


def audit_batch(deployment, work, items, timeout=3600):
    """items are (task_id, bundle). Return same-order audit records, never drop a failure."""
    work = work.resolve()
    work.mkdir(parents=True)
    mounts(deployment, "judge")
    data = Path(deployment["contexts"]) / "judge/data"
    tasks, results, bindings = [], [], []
    for index, (task, bundle) in enumerate(items):
        if task not in {r["id"] for r in deployment["tasks"]}:
            raise ValueError("Task outside release")
        public, private = data / "public" / task, data / "private" / task
        target = json.loads((public / "task.json").read_text())["target"]
        expected = json.loads((private / "package.json").read_text())["expected_target"]
        audits = {}
        results.append(audits)
        for kind in ("task", "progress"):
            code = bundle[kind]
            if not code.strip():
                continue
            entry = {"source_sha256": sha(code.encode()), "compiled": False, "declarations": []}
            audits[kind] = entry
            folder = work / f"{index}-{kind}"
            folder.mkdir()
            root = "/work/" + folder.name
            errors = [
                s
                for s in source_policy(code)
                if s not in ("forbidden source token: sorry", "forbidden source token: admit")
            ]
            if errors:
                entry["diagnostics"] = "\n".join(errors)
                continue
            for name, src in [
                ("foundation", (public / "Foundation.lean").read_text()),
                ("expected", (private / "Expected.lean").read_text()),
                ("submission", code),
            ]:
                (folder / (name + ".lean")).write_text(split_header(src)[1])
            direction = bundle["direction"] if kind == "task" else "local"
            claims = [target] if kind == "task" else [c["name"] for c in bundle["claims"]]
            tasks.append(
                {
                    "id": task,
                    "target": target,
                    "expected_target": expected,
                    "research": direction,
                    "output": root,
                    "claims": claims,
                    "foundation_body": root + "/foundation.lean",
                    "expected_body": root + "/expected.lean",
                    "submission_body": root + "/submission.lean",
                }
            )
            bindings.append((entry, folder))
    if not tasks:
        return results
    write_json(
        work / "request.json",
        {"base_modules": ["Mathlib", "Batteries.Tactic.Alias"], "tasks": tasks},
    )
    cmd = docker_command(deployment, "judge", work, [])
    paths = ":".join("/opt/deps/" + k + "/.lake/build/lib/lean" for k in deployment["dependencies"])
    cmd = cmd[:-1] + [
        "--pull",
        "never",
        "--env",
        "LEAN_PATH=" + paths,
        "--entrypoint",
        "/opt/lean/bin/lean",
        cmd[-1],
        "--run",
        "/opt/math-gym/harness/lean_tasks/Worker.lean",
        "/work/request.json",
    ]
    with (work / "worker.log").open("w") as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=timeout, check=True)
    for entry, folder in bindings:
        row = json.loads((folder / "native-result.json").read_text())
        if row.get("status") != "audited":
            raise RuntimeError("Independent verification failed in " + folder.name)
        entry.update(row, diagnostics=(folder / "diagnostics.txt").read_text())
    return results


def accepted(audit):
    return any(
        d["trusted"] and d["target_match"] for d in audit.get("task", {}).get("declarations", [])
    )
