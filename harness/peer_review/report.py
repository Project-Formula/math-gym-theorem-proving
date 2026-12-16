"""Revalidate responses and report each judge and criterion separately."""
import fcntl
import json
import time
import os
from collections import Counter
from statistics import mean, median, stdev

from .prepare import encode
from .run import assess, freeze, history, save
from .validate import CRITERIA, CURRENT, LEGACY

LABELS = dict(sol="GPT-6.1 Sol", astra="GPT-6 Astra", kimi="Kimi K3.1 Pro", deep="DeepSeek V4 Pro")


def collect(directory, plan, packets):
    config, protocol = plan["config"], plan["protocol"]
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
                if protocol == LEGACY:
                    result.update(state="fixed_zero", total=0)
                else:
                    result.update(state="no_answer")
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
                    review = assess(dict(model=model, **config["budget"]), row["meta"],
                                    row["content"], packet, protocol)
                    result.update(state="valid", attempt=row["attempt"], review=review)
                    if protocol == LEGACY:
                        total = sum(review[c]["score"] for c in CRITERIA)
                        if total != row["total"]:
                            raise ValueError("Recorded total differs from the saved review")
                        result["total"] = total
                    elif "total" in row:
                        raise ValueError("Unexpected total for independent ratings")
                else:
                    raise ValueError("Unknown attempt state")
        counts[result["state"]] += 1
        slots.setdefault((judge, solver, task), []).append(result)
    return slots, dict(counts), failed


def summarize(config, slots, protocol=CURRENT):
    if protocol == LEGACY:
        return legacy_summary(config, slots)
    tables = {}
    for judge in config["judges"]:
        cells = []
        for task in config["tasks"]:
            for solver in config["solvers"]:
                reps = sorted(slots[judge, solver, task], key=lambda r: r["repeat"])
                states = [r["state"] for r in reps]
                cell = dict(task=task, solver=solver, reviews=reps,
                            self_review=config["models"][judge] == config["models"][solver])
                if states == ["valid"] * config["repetitions"]:
                    cell["criteria"] = {}
                    for key in CRITERIA:
                        scores = [r["review"][key]["score"] for r in reps]
                        cell["criteria"][key] = dict(scores=scores, median=median(scores))
                elif states == ["no_answer"] * config["repetitions"]:
                    # A scoring rule, never a judge response or a sample of rating stability.
                    cell["fixed_scores"] = dict.fromkeys(CRITERIA, 0)
                cells.append(cell)
        tables[judge] = dict(cells=cells)
    return tables


def complete(summary):
    if summary.get("protocol", LEGACY) == LEGACY:
        return all(table["ranking"] for table in summary["judges"].values())
    return all(r["state"] in ("valid", "no_answer")
               for table in summary["judges"].values()
               for cell in table["cells"] for r in cell["reviews"])


def legacy_summary(config, slots):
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
    if summary.get("protocol", LEGACY) == LEGACY:
        return legacy_markdown(summary)
    counts, config = summary["counts"], summary["config"]

    def label(key):
        return LABELS.get(key, config["models"][key])

    lines = ["# Lean 证明互评", "",
             f'有效评审 {counts.get("valid", 0)} 份，计划调用 {summary["planned_calls"]} 次。'
             f'未作答 {counts.get("no_answer", 0)} 个评审位，缺档 {counts.get("missing", 0)} 个评审位。', "",
             "各项独立按 1–10 分评定。粗体为该项中位数，括号内按顺序列出三次原分。"
             "★ 表示匿名自评。确认未作答时各项按规则记 0 分，不计入有效评审。缺档和未收齐的评分留空。", "",
             "逐次理由、证据、缺口和不确定项见 [report.json](report.json)。", ""]
    for judge, data in summary["judges"].items():
        lines += [f"## {label(judge)} 担任裁判", ""]
        for task in config["tasks"]:
            lines += [f"### {task}", "",
                      "| 答卷 | 评审状态 | 数学洞察 | 数学进展 | 形式化正确性与稳健性 | 证明表达 |",
                      "| --- | --- | --- | --- | --- | --- |"]
            for cell in data["cells"]:
                if cell["task"] != task:
                    continue
                solver = label(cell["solver"]) + (" ★" if cell["self_review"] and "criteria" in cell else "")
                states = [r["state"] for r in cell["reviews"]]
                status = f'{states.count("valid")}/{config["repetitions"]}'
                if "no_answer" in states:
                    status = "未作答"
                elif "missing" in states:
                    status = "缺档"
                values = []
                for key in CRITERIA:
                    item = cell.get("criteria", {}).get(key)
                    if item is None:
                        values.append(str(cell.get("fixed_scores", {}).get(key, "—")))
                    else:
                        raw = "、".join(map(str, item["scores"]))
                        values.append(f'**{item["median"]}**（{raw}）')
                lines.append("| " + " | ".join([solver, status, *values]) + " |")
            lines.append("")
    return "\n".join(lines) + "\n"


def legacy_markdown(summary):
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
                   judges=summarize(config, slots, plan["protocol"]))
    if plan["protocol"] == CURRENT:
        summary["protocol"] = CURRENT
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
