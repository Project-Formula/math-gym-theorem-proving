"""Single-version answer selection and atomic checkpoints. Scratch is never a submission."""

import json
import os
import re
import tempfile

from harness.lean_tasks.public_tools import TOOLS, S, tool
from harness.lean_tasks.source import sha, strip_comments

CLAIM = {
    "type": "object",
    "properties": {"name": S, "assumptions": S, "relevance": S, "gap": S},
    "additionalProperties": False,
    "required": ["name", "assumptions", "relevance", "gap"],
}
BUNDLE = {
    "direction": {"type": "string", "enum": ["prove", "refute"]},
    "task": S,
    "progress": S,
    "claims": {"type": "array", "items": CLAIM, "maxItems": 12},
    "notes": S,
}
RESEARCH_TOOLS = [
    *TOOLS,
    tool("save_progress", "Replace the saved bundle. Continue this attempt.", BUNDLE),
    tool("submit_research", "Seal this entire bundle and finish this attempt.", BUNDLE),
]


def encode(value):
    return json.dumps(
        value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    )


def digest(value):
    return sha(encode(value).encode())


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        out.write(value if isinstance(value, str) else encode(value))
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


def simple(code):
    return {"task": code, "progress": "", "claims": [], "notes": "", "direction": "prove"}


def substantive(code):
    try:
        text = strip_comments(code)
    except ValueError:
        text = code
    return bool(
        re.search(r"\b(theorem|lemma|example|def|instance|structure|inductive|abbrev)\b", text)
    )


def validate(bundle, limit):
    if (
        not isinstance(bundle, dict)
        or set(bundle) != set(BUNDLE)
        or bundle["direction"] not in ("prove", "refute")
        or any(not isinstance(bundle[k], str) for k in ("task", "progress", "notes"))
        or not isinstance(bundle["claims"], list)
        or len(bundle["claims"]) > 12
        or len(encode(bundle).encode()) > limit
        or len(bundle["notes"]) > 4000
    ):
        raise ValueError("Bad bundle fields or size")
    if not any(substantive(bundle[k]) for k in ("task", "progress")):
        raise ValueError("Include Lean work, not just notes or library queries")
    seen = set()
    for c in bundle["claims"]:
        if (
            not isinstance(c, dict)
            or set(c) != set(CLAIM["required"])
            or any(not isinstance(v, str) or len(v) > 1500 for v in c.values())
            or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_'.]*", c["name"])
            or c["name"] in seen
        ):
            raise ValueError("Each claim needs a unique qualified name and three short notes")
        seen.add(c["name"])
    if bool(bundle["progress"].strip()) != bool(seen):
        raise ValueError("Declare the local theorem names in Progress.lean")


class Archive:
    def __init__(self, path, limit):
        self.path = path
        self.limit = limit

    def save(self, kind, seq, bundle):
        if kind not in ("submitted", "saved", "check"):
            raise ValueError("Unknown snapshot kind")
        if kind != "check":
            validate(bundle, self.limit)
        if kind == "check" and not substantive(bundle["task"]):
            return None
        folder = self.path / kind / f"{seq:06d}"
        marker = folder / "snapshot.json"
        if marker.exists():
            if json.loads(marker.read_text())["sha256"] != digest(bundle):
                raise ValueError("Cannot rewrite a snapshot")
            return digest(bundle)
        if list(self.path.glob("submitted/*/snapshot.json")):
            raise ValueError("Attempt already sealed")
        for name, key in [
            ("Task.lean", "task"),
            ("Progress.lean", "progress"),
            ("claims.json", "claims"),
        ]:
            atomic(folder / name, bundle[key])
        atomic(
            marker,
            {"direction": bundle["direction"], "notes": bundle["notes"], "sha256": digest(bundle)},
        )
        return digest(bundle)

    def select(self):
        for kind in ("submitted", "saved", "check"):
            files = sorted(self.path.glob(kind + "/*/snapshot.json"))
            if not files:
                continue
            marker = files[-1]
            f = marker.parent
            b = json.loads(marker.read_text())
            h = b.pop("sha256")
            b.update(
                task=(f / "Task.lean").read_bytes().decode(),
                progress=(f / "Progress.lean").read_bytes().decode(),
                claims=json.loads((f / "claims.json").read_text()),
            )
            if h != digest(b):
                raise ValueError("Snapshot digest mismatch")
            return {"status": kind, "sequence": int(f.name), "sha256": h, "bundle": b}
        return {"status": "no_answer"}
