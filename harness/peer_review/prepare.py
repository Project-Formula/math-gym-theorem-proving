"""Verify the frozen input inventory and construct the only text a judge sees."""
import json
import re
from hashlib import sha256
from pathlib import Path

from harness.lean_tasks.source import split_header

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AXIOMS = ["propext", "Classical.choice", "Quot.sound"]
LOCATION = re.compile(r"^/[^\n]*?/(?:Submission)?Body\.lean:(\d+):\d+:[ \t]*", re.M)
IDENTITY = re.compile(
    r"\b(?:claude|anthropic|openai|gpt[- ]?\d|kimi|moonshot|deepseek|astra|codex|minimax|glm-\d)"
    r"|/(?:Users|home|work|private|tmp)/|sk-[a-z0-9_-]{16,}|BEGIN [A-Z ]*PRIVATE KEY", re.I
)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(text):
    return sha256(text.encode()).hexdigest()


def read_checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Input hash mismatch: {path}")
    return data.decode()


def lines(prefix, text):
    return [{"id": f"{prefix}{i}", "text": s} for i, s in enumerate(text.splitlines(), 1)]


def diagnostics(code, text):
    """Map compiler Body.lean lines back to candidate lines without exposing paths."""
    if not text.strip():
        return []
    matches = list(LOCATION.finditer(text))
    out = []

    def add(line, message):
        if message.strip():
            out.append(dict(id=f"D{len(out)+1}", line=line, message=message.strip()))

    add(None, text[:matches[0].start()] if matches else text)
    if matches:
        header, body = split_header(code)
        offset = len(header.splitlines())
        size = len(body.splitlines())
        for i, m in enumerate(matches):
            end = matches[i+1].start() if i+1 < len(matches) else len(text)
            n = int(m[1])
            add(f"C{n+offset}" if 1 <= n <= size else None, text[m.end():end])
    return out


def verdict(flag):
    if flag is not None and type(flag) is not bool:
        raise ValueError("Expected a boolean check or null")
    return "unknown" if flag is None else ("pass" if flag else "fail")


def checks(code, facts, target):
    compiled = verdict(facts.get("compiled"))
    match = verdict(facts.get("statement_matches")) if compiled == "pass" else "unknown"
    audit = facts.get("audit")
    trust, axioms, notes = {}, None, []
    kernel = "unknown"
    if audit is not None:
        t = audit["target"]
        if (compiled != "pass" or t["declaration"] != target
                or verdict(t["type_matches_original"]) != match):
            raise ValueError("Conflicting check and target audit")
        trust = t["trust"]
        axioms = trust.get("axioms")
        if audit["valid"] is True:
            if not (t["valid"] and t["is_theorem"] and audit["target_defined_in_submission"]
                    and trust["valid"] and match == "pass" and isinstance(axioms, list)
                    and set(axioms) <= set(AXIOMS)):
                raise ValueError("Inconsistent accepted audit")
            kernel = "pass"
    if compiled != "pass":
        notes.append("编译失败，未核实目标签名。" if compiled == "fail" else "无同版编译记录。")
    if kernel == "unknown":
        notes.append("未取得原目标的完整内核验收结果。")
    if not trust:
        notes.append("未取得目标依赖闭包审计。")
    return dict(compile=compiled, target_match=match, kernel=kernel,
                target_axiom_audit=verdict(trust.get("valid")), target_axioms=axioms,
                allowed_axioms=AXIOMS, target_depends_on_placeholder=(
                    "unknown" if axioms is None else ("yes" if "sorryAx" in axioms else "no")),
                open_goals=[] if kernel == "pass" else None,
                diagnostics=diagnostics(code, facts.get("diagnostics") or ""), limitations=notes)


def load_task(entry, *, full_problem=False):
    folder = ROOT / entry["public"]
    if folder != ROOT / "tasks/public" / entry["id"] or ".." in folder.parts:
        raise ValueError("Unexpected task path")
    meta = json.loads(read_checked(folder / "task.json", entry["task_sha256"]))

    def read(name):
        return read_checked(folder / name, meta["files_sha256"][name])

    # Omit the binary leaderboard grading policy and solver instructions.
    problem = read("PROBLEM.md")
    if not full_problem:
        problem = problem.split("\n## ", 1)[0]
    return meta["target"], dict(problem=problem.strip(),
                                foundation=read("Foundation.lean"), target=lines("T", read("Task.lean")))


def make_packet(folder, item, target, problem):
    status = item["status"]
    if status in ("no_answer", "missing"):
        if not item.get("reason") or (folder / "Task.lean").exists() or item.get("answer_sha256"):
            raise ValueError("Document absence explicitly and resolve conflicting answer records")
        return None
    if status not in ("submitted", "draft"):
        raise ValueError("Unknown answer status")
    code = read_checked(folder / "Task.lean", item["answer_sha256"])
    if not code.strip():
        raise ValueError("Classify empty records before review")
    facts = {}
    if item.get("checks_sha256"):
        facts = json.loads(read_checked(folder / "checks.json", item["checks_sha256"]))
    elif (folder / "checks.json").exists():
        raise ValueError("Unbound checks")
    if item.get("audit_sha256"):
        if json.loads(read_checked(folder / "audit.json", item["audit_sha256"])) != facts["audit"]:
            raise ValueError("Audit mismatch")
    if item.get("diagnostics_sha256"):
        if read_checked(folder / "diagnostics.txt", item["diagnostics_sha256"]) != facts["diagnostics"]:
            raise ValueError("Diagnostics mismatch")
    packet = dict(**problem, candidate=lines("C", code), checks=checks(code, facts, target))
    if IDENTITY.search(encode(packet)):
        raise ValueError(f"Review identity/path redactions for {folder}")
    return packet


def prepare(source, config):
    manifest = json.loads((ROOT / "tasks/manifest.json").read_text())
    if config["benchmark"] != manifest["id"]:
        raise ValueError("Benchmark mismatch")
    for key in ("judges", "solvers", "tasks"):
        values = config[key]
        if not values or len(set(values)) != len(values):
            raise ValueError(f"Empty or duplicate {key}")
    for name in config["judges"] + config["solvers"]:
        if not re.fullmatch("[a-zA-Z0-9_-]+", name) or not config["models"][name]:
            raise ValueError("Invalid model id")
    if config["repetitions"] != 3:
        raise ValueError("Protocol requires three independent reviews")
    records = json.loads((source / "index.json").read_text())
    index = {(r["task"], r["solver"]): r for r in records}
    expected = {(t, s) for t in config["tasks"] for s in config["solvers"]}
    if len(index) != len(records) or index.keys() != expected:
        raise ValueError("Inventory must exactly cover the requested tasks and solvers")
    tasks = {t["id"]: t for t in manifest["tasks"]}
    packets = {}
    for task in config["tasks"]:
        entry = tasks[task]
        target, problem = load_task(entry)
        for solver in config["solvers"]:
            item = index[task, solver]
            if item["task_sha256"] != entry["task_sha256"]:
                raise ValueError("Historical task differs from the frozen public task")
            packets[task, solver] = make_packet(source / task / solver, item, target, problem)
    return index, packets
