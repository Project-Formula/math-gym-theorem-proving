"""Compute within-judge ranks only. Fixed zeros count for ranking, never for stability."""

from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean, median

from harness.peer_review.validate import CRITERIA

from .answers import atomic
from .review import jobs
from .state import timing_records


def compute(db, inventory):
    plan = db.plan
    actors = plan["actors"]
    tasks = [t["id"] for t in plan["tasks"]]
    expected = {(t, a) for t in tasks for a in actors}
    by_key = {(i["task"], i["author"]): i for i in inventory}
    if set(by_key) != expected or len(inventory) != len(expected):
        raise ValueError("Inventory gap or duplicate")
    raw = defaultdict(dict)
    counts = Counter()
    for id_, job in jobs(plan, inventory):
        j, t, a, n = (job[k] for k in ("judge", "task", "author", "repeat"))
        if not job["packet"]:
            counts[by_key[t, a]["status"]] += 1
            continue
        val = db.get("review/" + id_)
        status = val["status"] if val else "pending"
        counts[status] += 1
        if status == "valid":
            raw[j, t, a][n] = [val["review"][k]["score"] for k in CRITERIA]
    result = {
        "mode": plan["mode"],
        "criteria": list(CRITERIA),
        "counts": dict(counts),
        "judges": {},
    }
    for j in actors:
        cells = []
        marks = defaultdict(list)
        for t in tasks:
            values = {}
            for a in actors:
                item = by_key[t, a]
                c = {
                    "task": t,
                    "author": a,
                    "status": item["status"],
                    "verified": item.get("verified"),
                }
                if item["status"] == "no_answer":
                    values[a] = [0] * 4
                    c["fixed_scores"] = values[a]
                elif len(raw[j, t, a]) == 3:
                    scores = [raw[j, t, a][n] for n in (1, 2, 3)]
                    values[a] = [median(x) for x in zip(*scores)]
                    c.update(scores=scores, median=values[a], blind_self=a == j)
                cells.append(c)
            if len(values) == len(actors):
                for a, col in values.items():
                    for i, v in enumerate(col):
                        marks[a].append(
                            1
                            + sum(
                                (s[i] > v) + 0.5 * (s[i] == v) for b, s in values.items() if a != b
                            )
                        )
        ranking = {}
        if all(len(marks[a]) == len(tasks) * 4 for a in actors):
            ranking = {a: mean(marks[a]) for a in sorted(actors, key=lambda x: mean(marks[x]))}
        result["judges"][j] = {"cells": cells, "mean_rank": ranking}
    comparisons = []
    for t in tasks:
        for a, b in combinations(actors, 2):
            if not all(len(raw[j, t, s]) == 3 for j in actors for s in (a, b)):
                continue
            votes = {}
            for j in actors:
                higher = []
                for k in range(4):
                    x, y = ([v[k] for v in raw[j, t, s].values()] for s in (a, b))
                    higher.append(a if min(x) > max(y) else b if min(y) > max(x) else None)
                votes[j] = higher

            def agree(judges, votes=votes):
                return [
                    col[0] if len(set(col)) == 1 else None
                    for col in zip(*(votes[j] for j in judges))
                ]

            comparisons.append(
                {
                    "task": t,
                    "a": a,
                    "b": b,
                    "stable_by_judge": votes,
                    "unanimous": agree(actors),
                    "others_only": agree([j for j in actors if j not in (a, b)]),
                }
            )
    result["comparisons"] = comparisons
    result["complete"] = all(x["mean_rank"] for x in result["judges"].values())
    return result


def publish(db, inventory):
    result = compute(db, inventory)
    result["timing"] = timing_records(db.db, db.plan)
    root = db.root / "reports"
    status = (
        "模拟数据，禁止发布为模型成绩" if result["mode"] == "demo" else "独立评审，按裁判分别排名"
    )
    lines = [
        "# 开放题互评 · " + status,
        "",
        "评分按数学洞察、数学进展、形式化、表达排列。未作答按规则记 0 分，缺测留空。",
        "",
    ]
    for j, table in result["judges"].items():
        ranking = table["mean_rank"]
        lines.extend(
            [
                "## " + j,
                "",
                "平均名次　"
                + ("　".join(f"{a} {v:.3f}" for a, v in ranking.items()) or "尚未收齐"),
                "",
                "|题目|作者|来源|主目标通过|四项分数|",
                "|---|---|---|---|---|",
            ]
        )
        for cell in table["cells"]:
            scores = cell.get("median", cell.get("fixed_scores", []))
            text = " / ".join(map(str, scores)) or "—"
            check = {True: "通过", False: "未通过", None: "—"}[cell["verified"]]
            lines.append(f"|{cell['task']}|{cell['author']}|{cell['status']}|{check}|{text}|")
        lines.append("")
    lines += [
        "## 求解用时（秒）",
        "",
        "有效时间包括模型请求往返和本地工具执行。排队、环境准备、故障和暂停单列。详见 report.json。",
        "",
        "|题目 / 模型|实际经过|有效|模型|工具|中转排队|本地排队|环境准备|故障|暂停|",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for key, t in sorted(result["timing"].items()):
        values = [
            t[field + "_seconds"]
            for field in (
                "elapsed",
                "active",
                "provider",
                "tool",
                "relay_queue",
                "lean_queue",
                "setup",
                "fault",
                "paused",
            )
        ]
        lines.append("|" + key[6:-4] + "|" + "|".join(f"{x:.3f}" for x in values) + "|")
    atomic(root / "report.md", "\n".join(lines))
    atomic(root / "report.json", result)
    return result
