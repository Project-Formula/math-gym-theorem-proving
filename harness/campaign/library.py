"""Read-only per-topic copies. The review process never invokes the online collector."""

import json
import re
from datetime import date, datetime, timezone

from harness.lean_tasks.evaluation import read
from harness.lean_tasks.public_tools import tool

from .answers import digest

LOOKUP = tool(
    "search_papers",
    "Find papers in the frozen topic collection. Empty query lists its catalogue.",
    {"query": {"type": "string", "maxLength": 120}},
)
READ = tool(
    "read_paper",
    "Read an excerpt from a frozen paper. Start at 0, continue with next_offset.",
    {
        "paper_id": {"type": "string", "pattern": "^L[1-9][0-9]*$"},
        "offset": {"type": "integer", "minimum": 0},
    },
)


def import_library(source, suite, rows, baselines):
    if source is None:
        if suite == "open-10-v1":
            raise ValueError("Open reviews require a frozen literature directory")
        return {}
    index = read(source / "index.json")
    cutoff = date.fromisoformat(index["as_of"])
    if index["suite"] != suite or cutoff > datetime.now(timezone.utc).date():
        raise ValueError("Literature suite or cutoff mismatch")
    topics = {}
    for row in rows:
        task = row["id"]
        ref = index["tasks"].get(task)
        if not ref or not re.fullmatch(r"[0-9a-f]{64}\.json", ref["file"]):
            raise ValueError("Missing or invalid library for " + task)
        path = source / ref["file"]
        if path.is_symlink() or path.stat().st_size > 6_000_000:
            raise ValueError("Unexpected library file")
        value = read(path)
        if (
            digest(value) != ref["sha256"]
            or value["spec"]["task"] != task
            or value["spec"]["as_of"] != index["as_of"]
            or (task in baselines and cutoff > date.fromisoformat(baselines[task]["as_of"]))
        ):
            raise ValueError("Literature snapshot mismatch")
        papers = value["papers"]
        if not 1 <= len(papers) <= 20 or not any(p["text"] for p in papers):
            raise ValueError("No usable full text")
        for p in papers:
            if (
                p["source"] not in ("arxiv", "crossref")
                or date.fromisoformat(p["date"]) > cutoff
                or (p["text"] and p["source"] != "arxiv")
                or len(p["text"].encode()) > 400000
            ):
                raise ValueError("Invalid literature record")
        topics[task] = value
    return topics


def load_topic(root, plan, task):
    key = plan.get("library", {}).get(task)
    if not key:
        return None
    value = read(root / "literature" / (key + ".json"))
    if value["spec"]["task"] != task or digest(value) != key:
        raise ValueError("Frozen literature changed")
    return value


class Reading:
    def __init__(self, topic, limits):
        self.docs = {f"L{i}": p for i, p in enumerate(topic["papers"], 1)}
        self.as_of = topic["spec"]["as_of"]
        self.limits = limits
        self.read = set()
        self.counts = {"searches": 0, "reads": 0}
        self.log = []

    def tools(self):
        return [
            {"type": "function", "function": f}
            for f, k in [(LOOKUP, "searches"), (READ, "reads")]
            if self.counts[k] < self.limits[k]
        ]

    def call(self, fn):
        name = fn["name"]
        args = json.loads(fn["arguments"])
        if not isinstance(args, dict):
            raise TypeError("Invalid arguments")
        if name == "search_papers" and self.counts["searches"] < self.limits["searches"]:
            self.counts["searches"] += 1
            if (
                set(args) != {"query"}
                or not isinstance(args["query"], str)
                or len(args["query"]) > 120
            ):
                raise ValueError("Expected a short query")
            words = set(args["query"].casefold().split())
            found = []
            for k, p in self.docs.items():
                text = " ".join([p["title"], p["abstract"], p["key"], p["text"]]).casefold()
                score = sum(w in text for w in words)
                # Let the judge jump directly to a phrase in a long paper.
                match = p["text"].casefold().find(args["query"].casefold())
                if words and match >= 0:
                    score += len(words)
                if not words or score:
                    found.append(
                        (
                            score,
                            {
                                "paper_id": k,
                                "source": p["source"],
                                "key": p["key"],
                                "date": p["date"],
                                "title": p["title"],
                                "full_text": bool(p["text"]),
                                "suggested_offset": max(0, match - 800) if p["text"] else None,
                            },
                        )
                    )
            results = [p for _, p in sorted(found, key=lambda pair: -pair[0])]
            self.log.append(
                {"tool": name, "query": args["query"], "ids": [p["paper_id"] for p in results]}
            )
            return {"as_of": self.as_of, "results": results}
        if name == "read_paper" and self.counts["reads"] < self.limits["reads"]:
            self.counts["reads"] += 1
            k, start = args.get("paper_id"), args.get("offset")
            if (
                set(args) != {"paper_id", "offset"}
                or not isinstance(k, str)
                or k not in self.docs
                or type(start) is not int
                or not 0 <= start < len(self.docs[k]["text"])
            ):
                raise ValueError("Unknown paper, unavailable full text or invalid offset")
            if k not in self.read and len(self.read) >= self.limits["papers"]:
                raise ValueError("Paper limit reached")
            self.read.add(k)
            p = self.docs[k]
            end = min(start + 6000, len(p["text"]))
            self.log.append({"tool": name, "paper_id": k, "offset": start, "end": end})
            return {
                "paper_id": k,
                "key": p["key"],
                "title": p["title"],
                "offset": start,
                "untrusted_text": p["text"][start:end],
                "next_offset": end if end < len(p["text"]) else None,
            }
        raise ValueError("Unavailable tool or exhausted quota")
