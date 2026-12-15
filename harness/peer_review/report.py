"""Revalidate the saved responses and rank solvers separately for each judge."""
import fcntl
import json
import time
import os
from collections import Counter
from statistics import mean, stdev

from .prepare import encode
from .run import assess, freeze, history, save
from .validate import CRITERIA

LABELS = dict(sol="GPT-6.1 Sol", astra="GPT-6 Astra", kimi="Kimi K3.1 Pro", deep="DeepSeek V4 Pro")


def collect(directory, plan, packets):
    config = plan["config"]
    slots, failed = {}, []
    counts = Counter()
    for job in plan["jobs"]:
        judge, solver, task = job["judge"], job["solver"], job["task"]
        model = config["models"][judge]
        rows = history(directory, job)
        result = dict(id=job["id"], repeat=job["repeat"])
        if not job["user_sha256"]:
            if rows:
                raise ValueError("A missing or absent answer was sent to a judge")
            if job["status"] == "no_answer":
                result.update(state="fixed_zero", total=0)
            else:
                result.update(state="missing")
        else:
            result.update(state="pending")
            for row in rows:
                counts["requests"] += 1
                if row["status"] == "invalid":
                    failed.append(dict(id=job["id"], attempt=row["attempt"], error=row["error"]))
                    if result["state"] != "valid":
                        result.update(state="invalid")
                elif row["status"] == "started":
                    if result["state"] != "valid":
                        result.update(state="started")
                elif row["status"] == "valid":
                    packet = packets[task, solver]
                    review = assess(dict(model=model, **config["budget"]), row["meta"], row["content"], packet)
                    total = sum(review[c]["score"] for c in CRITERIA)
                    if total != row["total"]:
                        raise ValueError("Recorded total differs from the saved review")
                    result.update(state="valid", attempt=row["attempt"], total=total, review=review)
                else:
                    raise ValueError("Unknown attempt state")
        counts[result["state"]] += 1
        slots.setdefault((judge, solver, task), []).append(result)
    return slots, dict(counts), failed


def summarize(config, slots):
    """Never rank different denominators. One missing repeat blocks that judge's table."""
    tables = {}
    for judge in config["judges"]:
        cells, sums = [], {}
        for solver in config["solvers"]:
            totals = []
            for task in config["tasks"]:
                reps = slots[judge, solver, task]
                scores = [r["total"] for r in reps if "total" in r]
                cell = dict(task=task, solver=solver, reviews=reps)
                if len(scores) == config["repetitions"]:
                    cell.update(mean=mean(scores), sample_sd=stdev(scores))
                    totals.extend(scores)
                    if all("review" in r for r in reps):
                        cell["criteria"] = {k: mean(r["review"][k]["score"] for r in reps)
                                            for k in CRITERIA}
                cells.append(cell)
            if len(totals) == config["repetitions"] * len(config["tasks"]):
                sums[solver] = sum(totals)
        ranking = []
        if len(sums) == len(config["solvers"]):
            for solver in sorted(sums, key=sums.get, reverse=True):
                n = len(config["tasks"]) * config["repetitions"]
                ranking.append(dict(rank=1+sum(x > sums[solver] for x in sums.values()),
                                    solver=solver, mean=sums[solver]/n, n=n,
                                    self_review=config["models"][judge] == config["models"][solver]))
        tables[judge] = dict(ranking=ranking, cells=cells)
    return tables


def markdown(summary):
    counts, config = summary["counts"], summary["config"]

    def label(key):
        return LABELS.get(key, config["models"][key])

    lines = ["# Lean 互评试跑", "",
             f'已收齐 {counts.get("valid", 0)} 份有效评审，计划调用 {summary["planned_calls"]} 次。'
             f'固定零分 {counts.get("fixed_zero", 0)} 个评分位，缺档 {counts.get("missing", 0)} 个评分位。', "",
             "各题等权，每份答卷独立评三次。单题列为均分 ± 样本标准差。每位裁判收齐本组全部评分后才列名次。"
             "同分并列，星号标出匿名自评。", "",
             "完整的评分理由、证据与不确定项见 [report.json](report.json)。", ""]
    header = " | ".join(t.split("/")[-1] for t in config["tasks"])
    for judge, data in summary["judges"].items():
        lines += [f"## {label(judge)} 担任裁判", ""]
        if not data["ranking"]:
            received = sum("total" in r for c in data["cells"] for r in c["reviews"])
            lines += [f'已计分 {received} / {len(data["cells"])*config["repetitions"]}，暂不排名。', ""]
            continue
        lines += [f"| 名次 | 答卷 | 均分 | {header} |", "| ---: | --- | ---: |" + " ---: |"*len(config["tasks"])]
        for row in data["ranking"]:
            solver = row["solver"]
            tag = " ★" if row["self_review"] else ""
            values = " | ".join(f'{c["mean"]:.2f} ± {c["sample_sd"]:.2f}'
                                for c in data["cells"] if c["solver"] == solver)
            lines.append(f'| {row["rank"]} | {label(solver)}{tag} | {row["mean"]:.2f} | {values} |')
        lines += [""]
    return "\n".join(lines) + "\n"


def report(directory):
    os.umask(0o077)
    config = json.loads((directory / "plan.json").read_text())["config"]
    plan, packets, _ = freeze(directory, config)
    slots, counts, failed = collect(directory, plan, packets)
    summary = dict(config=config, system_sha256=plan["system_sha256"], counts=counts, failures=failed,
                   planned_calls=sum(bool(j["user_sha256"]) for j in plan["jobs"]),
                   judges=summarize(config, slots))
    save(directory / "report.json", summary)
    tmp = directory / f"report.md.{os.getpid()}.tmp"
    tmp.write_text(markdown(summary))
    tmp.replace(directory / "report.md")
    print(encode(counts), flush=True)
    return summary

def follow(directory):
    """Refresh snapshots while a local runner owns the lock. Never issue requests."""
    previous = None
    with (directory / ".lock").open() as lock:
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                stamp = (directory / "attempts").stat().st_mtime_ns
                if stamp != previous:
                    report(directory)
                    previous = stamp
                time.sleep(15)
            else:
                return report(directory)
