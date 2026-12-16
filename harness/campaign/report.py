"""Compute within-judge ranks only. Fixed zeros count for ranking, never for stability."""

from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean, median

from harness.peer_review.validate import CRITERIA

from .answers import atomic
from .review import jobs
from .state import timing_records

RELATIONS = {
    "weaker": "弱于",
    "matches": "复现",
    "improves": "可能改善",
    "incomparable": "不可比",
    "uncertain": "待定",
    "not_provided": "无基线",
}


def publication_result(rounds):
    """Count a manuscript once per judge. Never average category codes."""
    if len(rounds) == 1 and rounds[0]:
        return rounds[0]["verdict"]
    if len(rounds) != 3 or not all(rounds):
        return "pending"
    verdict, count = Counter(item["verdict"] for item in rounds).most_common(1)[0]
    return verdict if count >= 2 else "split"


def compute(db, inventory):
    plan = db.plan
    actors = plan["actors"]
    reps = plan["review"]["repetitions"]
    repeats = range(1, reps + 1)
    tasks = [t["id"] for t in plan["tasks"]]
    expected = {(t, a) for t in tasks for a in actors}
    by_key = {(i["task"], i["author"]): i for i in inventory}
    if set(by_key) != expected or len(inventory) != len(expected):
        raise ValueError("Inventory gap or duplicate")
    reporting = plan["review"].get("reporting", {})
    bands = reporting.get("verdicts", [])
    recommendations = defaultdict(dict)
    raw = defaultdict(dict)
    assessments = defaultdict(dict)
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
            review = val["review"]
            raw[j, t, a][n] = [review[k]["score"] for k in CRITERIA]
            if bands:
                recommendations[j, t, a][n] = review["recommendation"]
            if "comparison" in review:
                assessments[j, t, a][n] = dict(
                    **review["comparison"],
                    evidence=review["progress"]["evidence"],
                    uncertainty=review["uncertainty"],
                    literature_citations=review.get("literature_citations", []),
                    reading=val.get("literature_log", []),
                    turns=val.get("turns", 1),
                    provider_seconds=val.get("provider_seconds"),
                )
    result = {
        "mode": plan["mode"],
        "criteria": list(CRITERIA),
        "counts": dict(counts),
        "judges": {},
        "review_protocol": plan["review"]["id"],
        "reporting": reporting,
        "baselines": plan.get("baselines", {}),
        "library": plan.get("library", {}),
    }
    for j in actors:
        cells = []
        marks = defaultdict(list)
        counts_by_author = {
            a: dict.fromkeys(
                [*bands, "split", "unable_to_assess", "no_answer", "missing", "pending"], 0
            )
            for a in actors
        }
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
                elif len(raw[j, t, a]) == reps:
                    scores = [raw[j, t, a][n] for n in repeats]
                    values[a] = [median(x) for x in zip(*scores)]
                    c.update(scores=scores, median=values[a], blind_self=a == j)
                if assessments[j, t, a]:
                    c["assessments"] = [assessments[j, t, a].get(n) for n in repeats]
                if bands:
                    if not item.get("packet"):
                        decision = "no_answer" if item["status"] == "no_answer" else "missing"
                    else:
                        rounds = [recommendations[j, t, a].get(n) for n in repeats]
                        c["recommendations"] = rounds
                        decision = publication_result(rounds)
                    c["publication"] = decision
                    counts_by_author[a][decision] += 1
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
        table = {"cells": cells, "mean_rank": ranking}
        if bands:
            table["publication_counts"] = counts_by_author
            table["dimension_mean_rank"] = {
                a: {k: mean(marks[a][i :: len(CRITERIA)]) for i, k in enumerate(CRITERIA)}
                for a in ranking
            }
        result["judges"][j] = table
    comparisons = []
    for t in tasks:
        for a, b in combinations(actors, 2):
            if not all(len(raw[j, t, s]) == reps for j in actors for s in (a, b)):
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
    if len(actors) == 1:
        result["single_model"] = True
        for table in result["judges"].values():
            table["mean_rank"] = {}
            table["dimension_mean_rank"] = {}
    return result


def publication_lines(table, bands, *, single=False):
    lines = [
        "四维平均名次（越小越好）",
        "",
        "|作者|数学洞察|数学进展|形式化|表达|",
        "|---|---|---|---|---|",
    ]
    for author, values in table["dimension_mean_rank"].items():
        lines.append(f"|{author}|" + "|".join(f"{values[k]:.3f}" for k in CRITERIA) + "|")
    if not table["dimension_mean_rank"]:
        lines.append("|尚未收齐|—|—|—|—|")
    if single:
        lines = []
    lines.extend(
        [
            "",
            "发表建议（单轮原始意见，置信度不加权）"
            if single
            else "发表建议（每题一次，三轮至少两轮同档才归档，置信度不加权）",
            "",
            "|作者|"
            + "|".join(b.replace("_", " ").title() for b in bands)
            + "|分歧|无法评价|未作答|缺测|未收齐|",
            "|---|" + "---|" * (len(bands) + 5),
        ]
    )
    for a, counts in table["publication_counts"].items():
        keys = [*bands, "split", "unable_to_assess", "no_answer", "missing", "pending"]
        lines.append(f"|{a}|" + "|".join(str(counts[k]) for k in keys) + "|")
    lines.extend(
        [
            "",
            "|题目|作者|发表建议汇总|逐轮建议及置信度（1–5）|",
            "|---|---|---|---|",
        ]
    )
    for cell in table["cells"]:
        votes = " / ".join(
            entry["verdict"] + f" ({entry['confidence']})" if entry else "—"
            for entry in cell.get("recommendations", [])
        )
        lines.append(f"|{cell['task']}|{cell['author']}|{cell['publication']}|{votes or '—'}|")
    return lines + [""]


def publish(db, inventory):
    result = compute(db, inventory)
    result["timing"] = timing_records(db.db, db.plan)
    root = db.root / "reports"
    status = (
        "模拟数据，禁止发布为模型成绩" if result["mode"] == "demo" else "独立评审，按裁判分别排名"
    )
    single = result.get("single_model", False)
    if single:
        status = "单题稳定性试跑，仅供调试"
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
                "单模型自评，不排名"
                if single
                else "平均名次　"
                + ("　".join(f"{a} {v:.3f}" for a, v in ranking.items()) or "尚未收齐"),
                "",
                *(
                    publication_lines(table, result["reporting"]["verdicts"], single=single)
                    if "publication_counts" in table
                    else []
                ),
                "|题目|作者|来源|主目标通过|四项分数|基线比较（逐轮）|正文引用（逐轮）|",
                "|---|---|---|---|---|---|---|",
            ]
        )
        for cell in table["cells"]:
            scores = cell.get("median", cell.get("fixed_scores", []))
            text = " / ".join(map(str, scores)) or "—"
            check = {True: "通过", False: "未通过", None: "—"}[cell["verified"]]
            relations = (
                " / ".join(
                    RELATIONS[a["relation"]] if a else "—" for a in cell.get("assessments", [])
                )
                or "—"
            )
            citations = (
                " / ".join(
                    ", ".join(a["literature_citations"]) if a and a["literature_citations"] else "—"
                    for a in cell.get("assessments", [])
                )
                or "—"
            )
            lines.append(
                f"|{cell['task']}|{cell['author']}|{cell['status']}|{check}|{text}|{relations}|{citations}|"
            )
        lines.append("")
    lines += [
        "## 求解用时（秒）",
        "",
        "有效时间包括模型请求往返和本地工具执行。排队、环境准备、故障和暂停单列。详见 report.json。",
        "",
        "|题目 / 模型|实际经过|有效|模型|工具合计|其中搜索|中转排队|Lean 排队|搜索排队|环境准备|故障|暂停|",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for key, t in sorted(result["timing"].items()):
        values = [
            t[field + "_seconds"]
            for field in (
                "elapsed",
                "active",
                "provider",
                "tool",
                "search",
                "relay_queue",
                "lean_queue",
                "search_queue",
                "setup",
                "fault",
                "paused",
            )
        ]
        lines.append("|" + key[6:-4] + "|" + "|".join(f"{x:.3f}" for x in values) + "|")
    atomic(root / "report.md", "\n".join(lines))
    atomic(root / "report.json", result)
    return result
