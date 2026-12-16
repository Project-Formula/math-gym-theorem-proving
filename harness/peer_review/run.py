"""Plan, dispatch and resume a blind review. The adapter owns all credentials."""
import fcntl
import json
import os
import random
import subprocess
import sys
import time
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path

from .prepare import HERE, digest, encode, prepare
from .validate import CRITERIA, CURRENT, LEGACY, SCHEMAS, validate

META = ("http", "model", "returned", "effort", "max_tokens", "in", "out", "reasoning",
        "seconds", "finish", "valid_transport", "error", "effort_echo", "cap_echo")


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, obj):
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def load_prompt(expected_hash=None, protocol=CURRENT):
    """Bind the prompt to its output protocol, including for frozen runs."""
    prompts = {
        CURRENT: ("judge-system.zh.txt",),
        LEGACY: ("judge-system.v3.zh.txt", "judge-system.v2.zh.txt", "judge-system.v1.zh.txt"),
    }
    for name in prompts.get(protocol, ()):
        system = (HERE / name).read_text()
        if expected_hash is None or digest(system) == expected_hash:
            return system
    raise ValueError("Frozen plan changed. No matching judge prompt.")


def freeze(directory, config):
    index, packets = prepare(directory / "source", config)
    path = directory / "plan.json"
    frozen = json.loads(path.read_text()) if path.exists() else None
    protocol = frozen["protocol"] if frozen is not None else CURRENT
    system = load_prompt(frozen["system_sha256"] if frozen is not None else None, protocol)
    jobs = []
    for judge in config["judges"]:
        rng = random.Random(f'{config["seed"]}/{judge}')
        for repeat in range(1, config["repetitions"] + 1):
            keys = list(packets)
            rng.shuffle(keys)
            for task, solver in keys:
                packet = packets[task, solver]
                identity = [judge, task, solver, repeat]
                jobs.append(dict(id=digest(encode(identity))[:24], judge=judge, solver=solver,
                                 task=task, repeat=repeat, status=index[task, solver]["status"],
                                 user_sha256=digest(encode(packet)) if packet else None))
    plan = dict(protocol=protocol, config=config, system_sha256=digest(system),
                schema_sha256=digest(encode(SCHEMAS[protocol])), source_sha256=digest(encode(list(index.values()))),
                jobs=jobs)
    if path.exists():
        if frozen != plan:
            raise ValueError("Frozen plan changed. Use a new directory for a new run.")
    else:
        if (directory / "attempts").exists():
            raise ValueError("Existing attempts without a plan")
        save(path, plan)
    (directory / "attempts").mkdir(exist_ok=True)
    return plan, packets, system


def request(adapter, envelope):
    try:
        res = subprocess.run([sys.executable, "-B", str(adapter)], input=encode(envelope),
                             capture_output=True, text=True, timeout=envelope["timeout_seconds"],
                             check=True)
        answer = json.loads(res.stdout)
        meta = {k: answer["meta"][k] for k in META if k in answer["meta"]}
        content = answer["content"]
        if not isinstance(content, str):
            raise ValueError("adapter")
        return meta, content
    except subprocess.TimeoutExpired:
        return {"error": "timeout"}, ""
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return {"error": "adapter"}, ""


def assess(envelope, meta, content, packet, protocol=CURRENT):
    if (meta.get("valid_transport") is not True or meta.get("http") != 200
            or meta.get("model") != envelope["model"] or meta.get("returned") != envelope["model"]
            or meta.get("finish") not in ("completed", "stop", "success") or meta.get("error")):
        raise ValueError("transport")
    for key in ("effort", "max_tokens"):
        if meta.get(key) != envelope[key]:
            raise ValueError("budget")
    if (meta.get("effort_echo") not in (None, envelope["effort"])
            or meta.get("cap_echo") not in (None, envelope["max_tokens"])
            or (meta.get("out") or 0) > envelope["max_tokens"]):
        raise ValueError("budget")
    return validate(content, packet, protocol)


def dispatch(directory, job, plan, adapter, system, packet, attempt):
    config = plan["config"]
    path = directory / "attempts" / f'{job["id"]}.{attempt}.json'
    judge = job["judge"]
    envelope = dict(judge=judge, model=config["models"][judge], system=system, user=encode(packet),
                    **config["budget"])
    record = dict(job=job, attempt=attempt, started=now(), status="started",
                  adapter_sha256=digest(adapter.read_text()))
    save(path, record)  # A crash leaves a visible claim. Never retry it implicitly.
    start = time.monotonic()
    meta, content = request(adapter, envelope)
    record.update(meta=meta, content=content, ended=now(), seconds=round(time.monotonic()-start, 2))
    try:
        review = assess(envelope, meta, content, packet, plan["protocol"])
        record.update(status="valid")
        if plan["protocol"] == LEGACY:
            record["total"] = sum(review[k]["score"] for k in CRITERIA)
    except ValueError as exc:
        record.update(status="invalid", error=str(exc))
    save(path, record)
    return {k: record.get(k) for k in ("status", "error", "seconds")} | {"judge": judge,
            "id": job["id"], "attempt": attempt, "transport_error": meta.get("error")}


def history(directory, job):
    rows = []
    for f in sorted((directory / "attempts").glob(job["id"] + ".*.json")):
        row = json.loads(f.read_text())
        if row["job"] != job or f.name != f'{job["id"]}.{row["attempt"]}.json':
            raise ValueError("Attempt identity mismatch")
        rows.append(row)
    if sum(r["status"] == "valid" for r in rows) > 1:
        raise ValueError("Multiple valid reviews of one slot")
    return rows


def execute(directory, plan, packets, system, adapter, limit, retry=False):
    config = plan["config"]
    # Round-robin across providers. Only one in flight per judge, two overall.
    queues = {j: deque() for j in config["judges"]}
    for job in plan["jobs"]:
        if not job["user_sha256"]:
            continue
        rows = history(directory, job)
        if not rows or (retry and all(r["status"] == "invalid" for r in rows)):
            queues[job["judge"]].append((job, len(rows)+1))
    pending, rotation = {}, deque(queues)
    failures = dict.fromkeys(queues, 0)
    count = 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        while True:
            for _ in range(len(rotation)):
                if len(pending) == 2 or count >= limit or (directory / "STOP").exists():
                    break
                name = rotation[0]
                rotation.rotate(-1)
                if not queues[name] or name in pending.values() or failures[name] >= 2:
                    continue
                job, attempt = queues[name].popleft()
                f = pool.submit(dispatch, directory, job, plan, adapter, system,
                                packets[job["task"], job["solver"]], attempt)
                pending[f] = name
                count += 1
            if not pending:
                break
            for f in wait(pending, return_when=FIRST_COMPLETED).done:
                judge = pending.pop(f)
                result = f.result()
                failures[judge] = 0 if result["status"] == "valid" else failures[judge]+1
                print(encode(result), flush=True)
    return count


def locked_run(directory, config, adapter=None, limit=0, retry=False):
    os.umask(0o077)
    with (directory / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan, packets, system = freeze(directory, config)
        jobs = plan["jobs"]
        print(encode(dict(slots=len(jobs), planned_calls=sum(bool(j["user_sha256"]) for j in jobs),
                          system_sha256=plan["system_sha256"])), flush=True)
        if adapter is not None:
            if not adapter.is_file() or limit < 1:
                raise ValueError("Provide an adapter and positive call limit")
            n = execute(directory, plan, packets, system, adapter, limit, retry)
            print(encode(dict(calls=n)), flush=True)
