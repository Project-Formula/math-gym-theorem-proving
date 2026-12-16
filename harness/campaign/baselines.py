"""Host-only Open 10 references. Never add the cards to a public task or worker overlay."""

import re
from datetime import date

from harness.lean_tasks.evaluation import ROOT, file_sha, read, valid_task_id
from harness.peer_review.prepare import IDENTITY, read_checked

from . import pilot
from .answers import encode


def check_anonymous(body):
    text = encode(body)
    if IDENTITY.search(text) or re.search(
        r"(?i)\b(?:gemini|google|deepseek|minimax|kimi|gpt)\b", text
    ):
        raise ValueError("Packet needs anonymity review")


def known_results(markdown):
    """Only extract the pinned research bullets, retaining citation labels and caveats."""
    start = "\n## 已知结果与参照\n"
    end = "\n## 如何比较答卷\n"
    if markdown.count(start) != 1 or markdown.count(end) != 1:
        raise ValueError("Missing or ambiguous baseline section")
    section, sep, _ = markdown.split(start)[1].partition(end)
    if not sep or not section.strip():
        raise ValueError("Empty baseline")
    entries = []
    for line in section.strip().splitlines():
        if not line.startswith("- **"):
            raise ValueError("Expected one result per baseline bullet")
        text = re.sub(r"\[([^\]]+)\]\(https://[^)]+\)", r"\1", line[2:])
        text = text.replace("**", "").strip()
        if not text or re.search(r"://|\]\(|\.\./", text):
            raise ValueError("Unexpected baseline link or empty text")
        entries.append({"id": f"B{len(entries) + 1}", "text": text})
    check_anonymous(entries)
    return entries


def snapshot(suite, rows):
    if suite == pilot.SUITE:
        fixed, _, card, as_of = pilot.packet()
        if rows != [fixed]:
            raise ValueError("Invalid pilot baseline")
        text = read_checked(
            ROOT / "research/baselines" / pilot.REFERENCE / card["baseline_file"],
            card["baseline_sha256"],
        )
        return {
            pilot.TASK: {
                "as_of": as_of,
                "card_sha256": card["baseline_sha256"],
                "entries": known_results(text),
            }
        }
    if suite == "solved-15-v1":
        return {}
    if suite != "open-10-v1":
        raise ValueError("Unknown baseline suite")
    base = ROOT / "research/baselines" / suite
    index = read(base / "manifest.json")
    cards = {c["id"]: c for c in index["tasks"]}
    if (
        index["schema"] != "math-gym-open-baselines/v1"
        or len(cards) != len(index["tasks"])
        or len(cards) != len(rows)
        or len(cards) != 10
        or cards.keys() != {row["id"] for row in rows}
    ):
        raise ValueError("Baseline inventory mismatch")
    as_of = date.fromisoformat(index["as_of"]).isoformat()
    result = {}
    for row in rows:
        key = row["id"]
        card = cards[key]
        if (
            not valid_task_id(key)
            or row.get("status_at_freeze") != "open"
            or row["public"] != f"tasks/public/{key}"
            or card["baseline_file"] != key.split("/")[-1] + ".md"
            or file_sha(ROOT / row["public"] / "PROBLEM.md") != card["problem_sha256"]
            or file_sha(ROOT / "research/candidates" / key / "Statement.lean")
            != card["statement_sha256"]
        ):
            raise ValueError(f"Baseline task mismatch: {key}")
        text = read_checked(base / card["baseline_file"], card["baseline_sha256"])
        if card["target"] not in text:
            raise ValueError(f"Baseline target mismatch: {key}")
        result[key] = {
            "as_of": as_of,
            "card_sha256": card["baseline_sha256"],
            "entries": known_results(text),
        }
    return result
