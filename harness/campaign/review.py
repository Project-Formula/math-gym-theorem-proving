"""Anonymous research packets, claim-specific evidence and independent judging."""

import json
import random
import re

from jsonschema import Draft202012Validator

from harness.lean_tasks.source import sha
from harness.peer_review.validate import CRITERIA, unique

from .answers import atomic, digest, encode
from .baselines import check_anonymous
from .library import Reading, load_topic
from .release import REVIEW, research_problem

VALIDATOR = Draft202012Validator(json.loads((REVIEW / "output.schema.json").read_text()))


def packet(row, bundle, audits, *, baseline=None):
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
    if not candidate:
        raise ValueError("Empty candidate")
    if row.get("status_at_freeze") == "open":
        if not baseline or not baseline["entries"]:
            raise ValueError("Open review needs a frozen baseline")
        body["baseline"] = baseline
    elif baseline is not None:
        raise ValueError("Unexpected baseline for solved calibration")
    check_anonymous(body)
    return body


def validate_review(text, body, read_ids=()):
    review = json.loads(text, object_pairs_hook=unique)
    if not VALIDATOR.is_valid(review):
        raise ValueError("schema")
    cited = set(review["literature_citations"])
    if not cited.issubset(read_ids) or cited != set(
        re.findall(r"\[(L[1-9][0-9]*)\]", review["comparison"]["reason"])
    ):
        raise ValueError(
            "Cite only papers read for this submission and name them in comparison.reason"
        )
    bounds = {"C": len(body["candidate"]), "T": len(body["target"])}
    baseline_ids = {e["id"] for e in body.get("baseline", {}).get("entries", [])}
    comparison = review["comparison"]
    relation = comparison["relation"]
    if baseline_ids:
        if relation == "not_provided" or not baseline_ids.intersection(
            review["progress"]["evidence"]
        ):
            raise ValueError("Progress must compare against the supplied baseline")
    elif relation != "not_provided":
        raise ValueError("Cannot claim a comparison without a baseline")
    if relation == "uncertain" and not review["uncertainty"]:
        raise ValueError("Explain the baseline uncertainty")
    complete = comparison["kind"] == "complete"
    gap = review["gap"]["kind"]
    if (
        complete != (review["progress"]["score"] == 10)
        or (complete and gap not in ("none", "local"))
        or (gap == "none" and not complete)
    ):
        raise ValueError("Inconsistent completion, math score or gap")
    checks = body["checks"]
    decision = review["recommendation"]
    if type(decision["confidence"]) is not int:
        raise ValueError("integer confidence required")
    if decision["verdict"] == "unable_to_assess" and not review["uncertainty"]:
        raise ValueError("Explain why the publication decision needs review")
    for key in (*CRITERIA, "gap", "recommendation"):
        if key in CRITERIA and type(review[key]["score"]) is not int:
            raise ValueError("integer")
        for ref in review[key]["evidence"]:
            if ref.startswith("B"):
                if ref not in baseline_ids:
                    raise ValueError("baseline_reference")
            elif ref.startswith("checks."):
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
    plan_hash = digest(plan)
    queues = []
    for judge in plan["actors"]:
        rng = random.Random(str(plan["seed"]) + "/" + judge)
        queue = []
        for repeat in range(1, plan["review"]["repetitions"] + 1):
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
                    "plan": plan_hash,
                }
                queue.append((digest(identity), identity))
        queues.append(queue)
    return [job for row in zip(*queues) for job in row]


def judge(db, job, provider, limit, retry, *, topic=None):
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
    if body.get("baseline") != plan["baselines"].get(identity["task"]):
        raise ValueError("Blind packet does not match the frozen task baseline")
    task = identity["task"]
    if topic is None:
        topic = load_topic(db.root, plan, task)
    if topic and (topic["spec"]["task"] != task or digest(topic) != plan["library"].get(task)):
        raise ValueError("Literature does not match the frozen task")
    limits = plan["review"]["literature"]
    visible_target = plan["review"]["visible_target_tokens"]
    reader = Reading(topic, limits) if topic else None
    messages = [
        {"role": "system", "content": plan["judge_prompt"]},
        {"role": "user", "content": encode(body)},
    ]
    ceiling = plan["protocol"]["limits"]["context_bytes"]
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    seconds = 0
    error = "Review turn limit reached"
    # A restart reconstructs the conversation from immutable receipts. The ledger only
    # dispatches previously unseen turns, including after a pause halfway through reading.
    for turn in range(1, limits["max_round_trips"] + 1):
        available = limits["total_tokens"] - usage["completion_tokens"]
        remaining = limits["active_seconds"] - seconds
        if available <= 0 or remaining <= 0:
            error = "Review budget exhausted"
            break
        tools = reader.tools() if reader else []
        if (
            turn == limits["max_round_trips"]
            or available <= visible_target
            or remaining <= 60
            or len(encode(messages).encode()) > ceiling - 40000
        ):
            tools = []
        # max_tokens includes hidden reasoning. Any reply may be the final one.
        request = {
            "messages": list(messages),
            "max_tokens": min(available, plan["review"]["max_tokens"]),
        }
        if tools:
            request.update(tools=tools, tool_choice="auto")
        elif reader and turn > 1:
            request["messages"].append(
                {"role": "user", "content": "查阅阶段已结束。请现在仅提交 JSON 审稿意见。"}
            )
        if len(encode(request).encode()) > ceiling:
            if turn == 1:
                raise ValueError("Packet too long for common context")
            error = "Review context exceeded"
            break
        receipt = f"review/{key}/{n}" + (f"/{turn}" if turn > 1 else "")
        result = db.request(
            receipt,
            identity["judge"],
            request,
            min(remaining, plan["review"]["timeout_seconds"]),
            provider,
            limit,
        )
        for k in usage:
            usage[k] += result["usage"][k]
        seconds += result["provider_seconds"]
        message = result["message"]
        calls = message.get("tool_calls")
        try:
            if (
                seconds > limits["active_seconds"]
                or usage["completion_tokens"] > limits["total_tokens"]
            ):
                raise ValueError("Review budget exhausted")
            if not calls:
                if result["finish"] not in ("stop", "completed"):
                    raise ValueError("truncated")
                value = validate_review(message["content"], body, reader.read if reader else ())
                state = {"status": "valid", "attempt": n, "review": value}
                error = None
                break
            if (
                not tools
                or not isinstance(calls, list)
                or len(calls) > 8
                or result["finish"] == "length"
            ):
                raise ValueError("Unexpected review tool calls")
            messages.append(message)
            ids = set()
            for call in calls:
                call_id = call["id"]
                if not isinstance(call_id, str) or not call_id or call_id in ids:
                    raise ValueError("Missing or repeated tool call ID")
                ids.add(call_id)
                seen = reader.read.copy()
                try:
                    response = reader.call(call["function"])
                except (ValueError, KeyError, TypeError):
                    response = {
                        "error": "Invalid literature request, unavailable text or exhausted quota"
                    }
                reply = {"role": "tool", "tool_call_id": call_id, "content": encode(response)}
                if len(encode(messages + [reply]).encode()) > ceiling - 4096:
                    reader.read = seen
                    if reader.log:
                        reader.log[-1]["withheld"] = True
                    reply["content"] = encode(
                        {"error": "No room for this excerpt. Finish the review."}
                    )
                messages.append(reply)
        except (ValueError, KeyError, TypeError) as exc:
            error = str(exc)[:120] or "Invalid review"
            break
    if error is not None:
        state = {"status": "invalid", "attempt": n, "error": error}
    state.update(
        turns=turn,
        provider_seconds=seconds,
        usage=usage,
        literature_log=reader.log if reader else [],
        library_sha256=plan["library"].get(task),
    )
    atomic(loc / (str(n) + ".json"), dict(**state, identity=identity))
    db.put("review/" + key, state)
    return state
