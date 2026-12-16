"""Inspect the design and estimate matrix sizes offline. No job creation or API client."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(path.read_bytes())


def pinned(item):
    raw = (ROOT / item["path"]).read_bytes()
    if sha256(raw).hexdigest() != item["sha256"]:
        raise ValueError(f"Historical file changed: {item['path']}")
    value = json.loads(raw)
    if value["id"] != item["id"]:
        raise ValueError(f"ID mismatch: {item['path']}")
    return value


def check_solved(index):
    manifest = pinned(index["manifest"])
    protocol = pinned(index["historical_protocol"])
    tasks = manifest["tasks"]
    ids = {t["id"] for t in tasks}
    if not (len(ids) == len(tasks) == index["task_count"] == protocol["task_count"] == 15
            and protocol["suite"] == manifest["id"] and index["status_at_freeze"] == "solved"
            and protocol["limits"]["wall_seconds"] == 7200):
        raise ValueError("Historical suite mismatch")
    for row in tasks:
        public = ROOT / row["public"]
        private = ROOT / row["private"]
        packet = pinned({"id": row["id"], "path": row["public"] + "/task.json",
                         "sha256": row["task_sha256"]})
        spec = read(private / "package.json")
        if spec["id"] != row["id"] or spec["public_task_sha256"] != row["task_sha256"]:
            raise ValueError("Wrong verifier binding for " + row["id"])
        files = [(public / k, v) for k, v in packet["files_sha256"].items()]
        files.append((private / "Expected.lean", spec["expected_sha256"]))
        for path, expected in files:
            if path.is_symlink() or sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Packet file changed: {path}")
    return len(tasks)


def estimate(plan, tasks, parallel, unanswered):
    participants = plan["participants"]
    routes = {m["alias"]: m["route"] for m in participants}
    if len(participants) != 5 or routes != dict(gpt="relay", gemini="relay",
            deepseek="official", kimi="official", minimax="official"):
        raise ValueError("Unexpected provider matrix")
    n = len(routes)
    solve, review = plan["solve"], plan["review"]
    if not (plan["stage"] == "design_only" and solve["attempts_per_model_task"] == 1
            and solve["active_seconds"] == 28800 and review["include_blind_self"]
            and review["repetitions"] == 3 and review["judges"] == "same_five"
            and review["confirmed_no_answer"] == 0 and review["missing"] is None):
        raise ValueError("Unexpected experiment design")
    attempts = tasks * n
    if not (1 <= tasks <= plan["planned_suite"]["task_count"] and 1 <= parallel <= n
            and 0 <= unanswered <= attempts):
        raise ValueError("Tasks, parallelism or confirmed nonanswers outside the planned matrix")
    hours = solve["active_seconds"] // 3600
    rounds = review["repetitions"]
    rated = attempts - unanswered
    return {
        "planned_open_tasks": tasks,
        "solve_attempts": attempts,
        "max_solver_hours": attempts * hours,
        "parallel_solvers_assumed": parallel,
        "ideal_hours_excluding_queues_and_faults": ((attempts + parallel - 1) // parallel) * hours,
        "confirmed_no_answer_positions": unanswered,
        "fixed_zero_review_slots_no_calls": unanswered * n * rounds,
        "review_slots_including_zeros": attempts * n * rounds,
        "min_review_calls_before_retries": rated * n * rounds,
        "max_review_calls_before_retries": rated * n * rounds * review["max_round_trips"],
        "per_judge_review_slots_with_answers": rated * rounds,
        "blind_self_slots_with_answers": rated * rounds,
        "cross_model_slots_with_answers": rated * (n - 1) * rounds,
    }


def main():
    plan = read(Path(__file__).with_name("plan.example.json"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=int, default=plan["planned_suite"]["task_count"])
    parser.add_argument("--parallel", type=int, default=len(plan["participants"]))
    parser.add_argument("--unanswered", type=int, default=0,
                        help="Number of confirmed nonanswers, excluding infrastructure errors.")
    args = parser.parse_args()
    try:
        solved = check_solved(read(ROOT / plan["known_suite"]))
        matrix = estimate(plan, args.tasks, args.parallel, args.unanswered)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({"mode": "offline_estimate_only",
                      "historical_packets_hash_checked": solved, **matrix}, indent=2))


if __name__ == "__main__":
    main()
