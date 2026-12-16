"""Anonymous research packets, claim-specific evidence and independent three-round judging."""

import json
import random
import re

from jsonschema import Draft202012Validator

from harness.lean_tasks.source import sha
from harness.peer_review.prepare import IDENTITY
from harness.peer_review.validate import CRITERIA, unique

from .answers import atomic, digest, encode
from .release import REVIEW, research_problem

VALIDATOR = Draft202012Validator(json.loads((REVIEW / "output.schema.json").read_text()))


def packet(row, bundle, audits):
    problem = research_problem(row)
    candidate = []
    checks = {"kernel": "unknown"}
    for part, filename in [("task", "Task.lean"), ("progress", "Progress.lean")]:
        code = bundle[part]
        if not code.strip():
            continue
        info = audits[part]
        if info["source_sha256"] != sha(code.encode()):
            raise ValueError("Audit belongs to another answer")
        start = len(candidate) + 1
        for text in code.splitlines():
            candidate.append({"id": "C" + str(len(candidate) + 1), "file": filename, "text": text})
        checks[part + "_lines"] = [start, len(candidate)]
        checks[part + "_compiled"] = info["compiled"]
        checks[part + "_diagnostics"] = re.sub(
            r"/work/[^\s:]+\.lean", filename, info["diagnostics"]
        )[:6000]
        for n, decl in enumerate(info["declarations"], 1):
            if part == "task":
                checks["kernel"] = "pass" if decl["target_match"] and decl["trusted"] else "fail"
                checks["target_match"] = decl["target_match"]
            else:
                checks["local_" + str(n)] = "pass" if decl["trusted"] else "fail"
        checks[part + "_audit"] = info["declarations"]
    body = dict(
        **problem,
        candidate=candidate,
        checks=checks,
        direction=bundle["direction"],
        claims=bundle["claims"],
        notes=bundle["notes"],
    )
    if (
        not candidate
        or IDENTITY.search(encode(body))
        or re.search(r"(?i)\b(?:gemini|google|deepseek|minimax|kimi|gpt)\b", encode(body))
    ):
        raise ValueError("Packet needs anonymity or content review")
    return body


def validate_review(text, body):
    review = json.loads(text, object_pairs_hook=unique)
    if not VALIDATOR.is_valid(review):
        raise ValueError("schema")
    bounds = {"C": len(body["candidate"]), "T": len(body["target"])}
    checks = body["checks"]
    for key in (*CRITERIA, "gap"):
        if key != "gap" and type(review[key]["score"]) is not int:
            raise ValueError("integer")
        for ref in review[key]["evidence"]:
            if ref.startswith("checks."):
                if ref[7:] not in checks:
                    raise ValueError("check_reference")
            else:
                m = re.fullmatch(r"([CT])(\d+)(?:-\1(\d+))?", ref)
                if not m or not 1 <= int(m[2]) <= int(m[3] or m[2]) <= bounds[m[1]]:
                    raise ValueError("line_reference")
    f = review["formal"]
    evidence = f["evidence"]
    if not any(x.startswith("C") for x in evidence):
        raise ValueError("formal needs code")
    if f["score"] >= 7:
        ok = False
        for ref in evidence:
            if (
                not re.fullmatch(r"checks\.(?:kernel|local_[1-9]\d*)", ref)
                or checks[ref[7:]] != "pass"
            ):
                continue
            start, end = checks["task_lines" if ref == "checks.kernel" else "progress_lines"]
            for code in evidence:
                m = re.fullmatch(r"C(\d+)(?:-C(\d+))?", code)
                if m and start <= int(m[1]) <= int(m[2] or m[1]) <= end:
                    ok = True
        if not ok:
            raise ValueError("no matching trusted declaration and code")
    return review


def jobs(plan, inventory):
    queues = []
    for judge in plan["actors"]:
        rng = random.Random(str(plan["seed"]) + "/" + judge)
        queue = []
        for repeat in (1, 2, 3):
            order = list(inventory)
            rng.shuffle(order)
            for item in order:
                identity = {
                    "judge": judge,
                    "repeat": repeat,
                    "task": item["task"],
                    "author": item["author"],
                    "packet": item.get("packet"),
                    "answer": item.get("answer"),
                    "plan": digest(plan),
                }
                queue.append((digest(identity), identity))
        queues.append(queue)
    return [job for row in zip(*queues) for job in row]


def judge(db, job, provider, limit, retry):
    key, identity = job
    plan = db.plan
    loc = db.root / "reviews" / key
    state = db.get("review/" + key)
    if state and (
        state["status"] == "valid"
        or not retry
        or state["attempt"] >= plan["review"]["max_attempts"]
    ):
        return state
    n = state["attempt"] + 1 if state else 1
    packet_id = identity["packet"]
    body = json.loads((db.root / "blind" / (packet_id + ".json")).read_text())
    if digest(body) != packet_id:
        raise ValueError("Changed blind packet")
    request = {
        "messages": [
            {"role": "system", "content": plan["judge_prompt"]},
            {"role": "user", "content": encode(body)},
        ],
        "max_tokens": plan["review"]["max_tokens"],
    }
    if len(encode(request).encode()) > plan["protocol"]["limits"]["context_bytes"]:
        raise ValueError("Packet too long for common context")
    result = db.request(
        "review/" + key + "/" + str(n),
        identity["judge"],
        request,
        plan["review"]["timeout_seconds"],
        provider,
        limit,
    )
    try:
        if result["finish"] not in ("stop", "completed"):
            raise ValueError("truncated")
        value = validate_review(result["message"]["content"], body)
        state = {"status": "valid", "attempt": n, "review": value}
    except (ValueError, KeyError, TypeError) as e:
        state = {"status": "invalid", "attempt": n, "error": str(e)[:120]}
    atomic(loc / (str(n) + ".json"), dict(**state, identity=identity, usage=result["usage"]))
    db.put("review/" + key, state)
    return state
