"""Offline by default. Only literature fetches public papers. Paid models require separate gates."""

import argparse
import json
import os
from pathlib import Path

from harness.campaign.campaign import create, execute, opened, status
from harness.campaign.pilot import SUITE as PILOT
from harness.campaign.release import prepare_release
from harness.campaign.state import Paused, inspect
from harness.lean_tasks.evaluation import read


def main(argv=None):
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    for command in (
        "literature",
        "demo",
        "prepare",
        "init",
        "solve",
        "verify",
        "review",
        "status",
        "reconcile",
    ):
        sub = cmds.add_parser(command)
        sub.add_argument("directory", type=Path)
        if command in ("demo", "init"):
            sub.add_argument(
                "--literature", type=Path, help="Frozen literature directory, mandatory for Open 10"
            )
        if command == "literature":
            sub.add_argument("--suite", choices=["open-10-v1", "solved-15-v1"], required=True)
        if command in ("demo", "prepare", "literature"):
            sub.add_argument("--task", action="append", default=[])
        if command == "prepare":
            sub.add_argument(
                "--suite", choices=["open-10-v1", "solved-15-v1", PILOT], required=True
            )
            sub.add_argument("--toolchain", type=Path, required=True)
            sub.add_argument("--dependencies", type=Path, required=True)
            sub.add_argument("--image", required=True, help="Existing offline public Docker image")
        if command in ("init", "solve", "verify", "review"):
            sub.add_argument("--release", type=Path, required=True)
        if command in ("init", "solve", "review"):
            sub.add_argument("--profiles", type=Path, required=True)
        if command in ("solve", "review"):
            sub.add_argument("--allow-paid", action="store_true", required=True)
            sub.add_argument("--max-requests", type=int, required=True)
        if command in ("solve", "demo", "review"):
            solving = command != "review"
            sub.add_argument(
                "--parallel",
                type=int,
                choices=range(1, 6),
                default=5 if solving else 1,
                help="Concurrent model lanes (solve defaults to 5)",
            )
            sub.add_argument(
                "--relay-limit",
                type=int,
                choices=(1, 2),
                default=2 if solving else 1,
                help="Simultaneous GPT / Gemini requests",
            )
            if solving:
                sub.add_argument(
                    "--search-parallel",
                    type=int,
                    choices=(1, 2),
                    default=1,
                    help="Concurrent one-shot CPU searches",
                )
                sub.add_argument(
                    "--lean-parallel",
                    type=int,
                    choices=range(1, 6),
                    default=1,
                    help="Maximum local public workers, including setup (default: 1)",
                )
        if command == "reconcile":
            sub.add_argument("--request-id", required=True)
            sub.add_argument("--evidence", type=Path, required=True)
        if command == "init":
            sub.add_argument("--budget-micros", type=int, required=True)
        if command == "review":
            sub.add_argument("--retry-invalid", action="store_true")
    a = parser.parse_args(argv)
    root = a.directory.resolve()
    cmd = a.command
    if cmd == "literature":
        from harness.campaign.fetch import build

        print(json.dumps(build(root, a.suite, a.task), ensure_ascii=False, indent=2))
        return
    if cmd == "status":
        print(json.dumps(inspect(root), ensure_ascii=False, indent=2))
        return
    if cmd == "prepare":
        dep = prepare_release(root, a.suite, a.task, a.dependencies, a.toolchain, a.image)
        print(json.dumps({"environment_id": dep["environment_id"], "tasks": len(dep["tasks"])}))
        return
    dep = read(a.release / "deployment.json") if hasattr(a, "release") else None
    profiles = read(a.profiles) if hasattr(a, "profiles") else None
    if cmd == "init":
        create(root, dep=dep, profiles=profiles, budget=a.budget_micros, literature=a.literature)
    if cmd == "demo" and not root.exists():
        create(
            root,
            demo_tasks=a.task or ["combinatorics/chowla-residue-sumsets"],
            literature=a.literature,
        )
    with opened(root) as db:
        try:
            if cmd == "reconcile":
                db.reconcile(a.request_id, read(a.evidence))
            if cmd == "demo":
                if db.plan["mode"] != "demo" or (
                    a.task and a.task != [r["id"] for r in db.plan["tasks"]]
                ):
                    raise ValueError("Use a fresh demo directory")
                for phase in ("solve", "verify", "review"):
                    execute(
                        db,
                        phase,
                        limit=100000,
                        parallel=a.parallel,
                        relay_limit=a.relay_limit,
                        lean_parallel=a.lean_parallel,
                        search_parallel=a.search_parallel,
                    )
            elif cmd in ("solve", "verify", "review"):
                execute(
                    db,
                    cmd,
                    dep=dep,
                    profiles=profiles,
                    paid=getattr(a, "allow_paid", False),
                    limit=getattr(a, "max_requests", 0),
                    parallel=getattr(a, "parallel", 1),
                    lean_parallel=getattr(a, "lean_parallel", 1),
                    search_parallel=getattr(a, "search_parallel", 1),
                    relay_limit=getattr(a, "relay_limit", 1),
                    retry=getattr(a, "retry_invalid", False),
                )
        except Paused as err:
            print("Paused:", err)
        finally:
            snapshot = status(db)
            print(json.dumps(snapshot, ensure_ascii=False, indent=2))
    if cmd in ("review", "demo") and not snapshot["complete"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
