"""Campaign orchestration. Each phase can be run separately and resumed."""

import fcntl
import random
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

from harness.lean_tasks.evaluation import ROOT, file_sha, read
from harness.providers.router import ROUTES, Router, check_profiles

from . import demo, pilot
from .answers import Archive, atomic, digest
from .baselines import snapshot
from .library import import_library, load_topic
from .release import REVIEW, SOLVE, mounts, research_prompts, suite_rows
from .report import publish
from .resources import LeanPool
from .review import jobs, judge, packet
from .solve import PublicSession, solve
from .state import Ledger, Paused, Pending
from .verify import accepted, audit_batch


def code_hash():
    return digest(
        {
            str(p.relative_to(ROOT)): file_sha(p)
            for parent in ("campaign", "lean_tasks", "peer_review", "providers")
            for p in sorted((ROOT / "harness" / parent).glob("*"))
            if p.suffix in (".py", ".lean", ".json") and not p.name.startswith("adapter")
        }
    )


def profile_fingerprint(profiles):
    return digest(
        {
            "profiles": profiles,
            "files": {
                s: file_sha(ROOT / s)
                for e in profiles.values()
                for s in e["profile"].get("adapter_source_files", [])
            },
        }
    )


def create(root, demo_tasks=None, dep=None, profiles=None, budget=None, literature=None):
    protocol = read(SOLVE / "protocol.json")
    solver_prompt, judge_prompt = research_prompts()
    if demo_tasks is not None:
        mode = "demo"
        tasks = suite_rows("solved-15-v1", demo_tasks)
        ceilings = dict.fromkeys(ROUTES, 0)
        budget = 0
    else:
        mode = "live"
        is_pilot = dep["suite"] == pilot.SUITE
        check_profiles(profiles, pilot=is_pilot)
        if is_pilot:
            solver_prompt = pilot.configure(protocol, solver_prompt)
        if type(budget) is not int or budget < 1:
            raise ValueError("An explicit campaign budget in micros is required")
        tasks = dep["tasks"]
        if tasks != suite_rows(
            dep["suite"], [x["id"] for x in tasks] if dep["suite"] == "solved-15-v1" else ()
        ):
            raise ValueError("Release does not match suite")
        for role in ("public", "judge"):
            spec, _ = mounts(dep, role)
            worker = "harness/lean_tasks/eval_worker.py"
            if dep["research_overlay"][role].get(worker) != file_sha(ROOT / worker):
                raise ValueError("Worker changed. Prepare a fresh release.")
            if spec.with_name("system-prompt.txt").read_text() != solver_prompt:
                raise ValueError("Release solver prompt changed")
            if read(spec) != {
                **protocol,
                "task_count": len(tasks),
                "suite": dep["suite"],
            }:
                raise ValueError("Protocol changed")
        ceilings = {k: v["max_request_micros"] for k, v in profiles.items()}
    protocol.update(task_count=len(tasks), suite=dep["suite"] if dep else "solved-15-v1")
    baselines = snapshot(protocol["suite"], tasks)
    if dep and dep.get("baselines_sha256") != digest(baselines):
        raise ValueError("Release baselines changed. Prepare a fresh release.")
    single = protocol["suite"] == pilot.SUITE
    routes = {"deepseek": ROUTES["deepseek"]} if single else ROUTES
    library = import_library(
        literature, pilot.REFERENCE if single else protocol["suite"], tasks, baselines
    )
    review = read(REVIEW / "protocol.json")
    if single:
        review.update(repetitions=1, max_attempts=1)
        review["reporting"]["rollup"] = "single_review"
    plan = {
        "library": {k: digest(v) for k, v in library.items()},
        "schema": "research-campaign/v1",
        "id": uuid.uuid4().hex,
        "mode": mode,
        "seed": 20261216,
        "tasks": tasks,
        "actors": list(routes),
        "routes": routes,
        "protocol": protocol,
        "solver_prompt": solver_prompt,
        "review": review,
        "judge_prompt": judge_prompt,
        "baselines": baselines,
        "schema_hash": file_sha(REVIEW / "output.schema.json"),
        "code": code_hash(),
        "environment": dep["environment_id"] if dep else "simulation",
        "deployment": digest(dep),
        "profiles": profile_fingerprint(profiles) if profiles else None,
        "models": {k: v["profile"]["model"] for k, v in profiles.items()} if profiles else {},
        "budget_micros": budget,
        "ceilings": ceilings,
    }
    root.mkdir(parents=True, exist_ok=False)
    for task, item in library.items():
        atomic(root / "literature" / (plan["library"][task] + ".json"), item)
    atomic(root / "plan.lock.json", plan)
    db = Ledger(root, plan, create=True)
    db.close()
    return plan


@contextmanager
def opened(root):
    plan = read(root / "plan.lock.json")
    if not (root / "state.sqlite").is_file():
        raise ValueError("Lost state. Never re-dispatch without reconciliation.")
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        db = Ledger(root, plan)
        try:
            yield db
        finally:
            db.export()
            db.close()


def status(db):
    stats = db.export()
    n = len(db.plan["tasks"]) * len(db.plan["actors"])
    states = [
        db.get("solve/" + r["id"] + "/" + a + "/a01")
        for r in db.plan["tasks"]
        for a in db.plan["actors"]
    ]
    inv = db.get("inventory")
    report = publish(db, inv) if inv else None
    return dict(
        mode=db.plan["mode"],
        solve_slots=n,
        sealed=sum(s and s["status"] == "sealed" or False for s in states),
        review_slots=n * len(db.plan["actors"]) * db.plan["review"]["repetitions"],
        counts=report["counts"] if report else {},
        complete=bool(report and report["complete"]),
        **stats,
    )


def verify(db, dep):
    if db.get("inventory") is not None:
        return db.get("inventory")
    work = db.root / "verify"
    entries = []
    queue = []
    for row in db.plan["tasks"]:
        for actor in db.plan["actors"]:
            key = "solve/" + row["id"] + "/" + actor + "/a01"
            state = db.get(key)
            if not state or state["status"] != "sealed":
                raise ValueError("All attempts must be sealed before verification")
            choice = Archive(
                db.root / key / "answers", db.plan["protocol"]["limits"]["answer_bytes"]
            ).select()
            if state["choice"] != {k: v for k, v in choice.items() if k != "bundle"}:
                raise ValueError("Missing or changed archive")
            item = {"task": row["id"], "author": actor, "status": choice["status"]}
            entries.append(item)
            if "bundle" in choice:
                item.update(answer=choice["sha256"], sequence=choice["sequence"])
                queue.append((row, choice["bundle"], item))
    jobs_ = [(r["id"], b) for r, b, _ in queue]
    if jobs_:
        results = (
            demo.offline_audit(jobs_)
            if db.plan["mode"] == "demo"
            else audit_batch(
                dep,
                work / ("batch-" + uuid.uuid4().hex),
                jobs_,
                timeout=max(3600, len(jobs_) * 600),
            )
        )
        for (row, b, item), audit in zip(queue, results, strict=True):
            pkt = packet(row, b, audit, baseline=db.plan["baselines"].get(row["id"]))
            h = digest(pkt)
            item.update(
                packet=h,
                verified=accepted(audit) if db.plan["mode"] != "demo" else None,
                direction=b["direction"],
                audit=digest(audit),
            )
            atomic(work / item["answer"] / (item["audit"] + ".json"), audit)
            atomic(db.root / "blind" / (h + ".json"), pkt)
    atomic(db.root / "inventory.json", entries)
    db.put("inventory", entries)
    return entries


def execute(
    db,
    phase,
    *,
    dep=None,
    profiles=None,
    paid=False,
    limit=0,
    retry=False,
    parallel=None,
    relay_limit=None,
    lean_parallel=1,
    search_parallel=1,
):
    p = db.plan
    if p["code"] != code_hash() or p["schema_hash"] != file_sha(REVIEW / "output.schema.json"):
        raise ValueError("Campaign implementation changed")
    live = p["mode"] == "live"
    suite = p["protocol"]["suite"]
    if (
        suite_rows(suite, [r["id"] for r in p["tasks"]] if suite == "solved-15-v1" else ())
        != p["tasks"]
    ):
        raise ValueError("Frozen manifest changed")
    if live and digest(dep) != p["deployment"]:
        raise ValueError("Supply unchanged release")
    if live and phase != "verify":
        if not paid or limit <= 0 or profile_fingerprint(profiles) != p["profiles"]:
            raise PermissionError("Requires explicit paid authorization, limit and frozen profiles")
        if phase == "solve":
            # Lazy compiler startup must not defer the overlay check past a paid call.
            mounts(dep, "public")
        provider = Router(profiles, allow_paid=True, pilot=suite == pilot.SUITE)
    else:
        provider = demo.fixture
    if not live and paid:
        raise ValueError("Cannot enable a provider in demo mode")
    if parallel is None:
        parallel = 5 if phase == "solve" else 1
    if relay_limit is None:
        relay_limit = 2 if phase == "solve" else 1
    if not 1 <= parallel <= 5 or not 1 <= relay_limit <= 2:
        raise ValueError("Bad concurrency")
    if phase == "verify":
        verify(db, dep)
        return
    if phase not in ("solve", "review"):
        raise ValueError("Unknown phase")
    if phase == "review":
        inventory = db.get("inventory")
        if not inventory:
            raise ValueError("Run verification first")
        topics = {r["id"]: load_topic(db.root, p, r["id"]) for r in p["tasks"]}
        matrix = jobs(p, inventory)
    if db.export()["unresolved"]:
        raise Pending("Request in doubt. Reconcile before continuing.")
    # One thread per actor at most. Each thread uses its own SQLite connection.
    base = db.export()["requests"]
    relay = threading.BoundedSemaphore(relay_limit)
    workers = LeanPool(lean_parallel) if phase == "solve" else None
    searches = LeanPool(search_parallel, search=True) if workers else None
    if workers:
        settings = {
            "parallel": parallel,
            "relay_limit": relay_limit,
            "lean_parallel": lean_parallel,
            "search_parallel": search_parallel,
        }
        db.put("scheduling/" + uuid.uuid4().hex, settings)
        db.put("latest_scheduling", settings)

    def dispatch(actor, body, timeout):
        try:
            return provider(actor, body, timeout)
        except Exception:
            # The provider may have already received the request. Stop every lane.
            (db.root / "STOP").touch()
            raise

    def lane(actor):
        local = Ledger(db.root, p)
        local.max_count = base + limit
        if ROUTES[actor] == "relay":
            local.gate = relay
        try:
            if phase == "solve":
                rows = list(p["tasks"])
                random.Random(str(p["seed"]) + "/" + actor).shuffle(rows)
                for row in rows:
                    if (db.root / "STOP").exists():
                        raise Paused("STOP")
                    if live:

                        def session(*args):
                            return PublicSession(dep, *args)
                    else:
                        session = demo.Session
                    solve(
                        local,
                        row,
                        actor,
                        dispatch,
                        limit,
                        session,
                        workers,
                        searches,
                        dep["images"]["public"]["id"] if live else None,
                    )
            else:
                for job in matrix:
                    if job[1]["judge"] == actor and job[1]["packet"]:
                        judge(local, job, dispatch, limit, retry, topic=topics[job[1]["task"]])
        finally:
            local.close()

    try:
        with ThreadPoolExecutor(max_workers=parallel) as pool:
            futures = [pool.submit(lane, a) for a in p["actors"]]
            for future in futures:
                future.result()
    finally:
        if workers:
            searches.close()
            workers.close()
