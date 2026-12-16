"""Resumable solve loop. Only model round trips and actual task tools spend time."""

import json
import re
import time
import uuid

from harness.lean_tasks.eval_driver import Worker

from .answers import RESEARCH_TOOLS, Archive, atomic, encode, simple
from .release import research_problem
from .resources import LeanPool
from .search import SEARCH, SearchSession
from .state import Paused, Pending, elapsed_summary, empty_overhead


class CheckLimit(Exception):
    """An explicit check deadline inside a healthy worker, not a lost connection."""


class PublicSession:
    def __init__(self, deployment, folder, task, task_hash):
        root = folder / "public" / uuid.uuid4().hex
        root.mkdir(parents=True)
        self.worker = Worker(deployment, root)
        self.ready = False
        try:
            reply = self.worker.call({"op": "select", "task": task})["result"]
            if reply["task_sha256"] != task_hash:
                raise ValueError("Different public packet")
        except Exception:
            self.worker.close()
            raise

    def prepare_check(self):
        if not self.ready:
            response = self.worker.call({"op": "prepare_check"}, timeout=1550)
            if response.get("result") != {"ready": True}:
                raise RuntimeError("Public compiler failed to initialize")
            self.ready = True

    def call(self, name, args, seconds):
        # The worker enforces the compute deadline. Allow transport and shutdown
        # grace so an actual compiler timeout is distinct from a dead container.
        r = self.worker.call(
            {"op": "tool", "name": name, "arguments": args, "active_seconds": seconds},
            timeout=seconds + 30,
        )
        if "error" in r:
            if r["error"].get("type") == "ValueError":
                return {"error": "Invalid tool arguments"}
            if name == "check_lean" and r["error"].get("type") == "TimeoutError":
                raise CheckLimit
            raise RuntimeError("Public Lean worker failed")
        return r["result"]

    def close(self):
        self.worker.close()


def run_tool(db, key, pool, factory, owner, name, args, seconds):
    try:
        with pool.lease(db, key, factory, owner) as slot:
            if (
                name == "check_lean"
                and isinstance(slot.session, PublicSession)
                and not slot.session.ready
            ):
                start = time.monotonic()
                try:
                    slot.session.prepare_check()
                except Exception:
                    db.overhead(key, "fault_seconds", time.monotonic() - start)
                    raise
                db.overhead(key, "setup_seconds", time.monotonic() - start)
                if (db.root / "STOP").exists():
                    raise Paused("STOP")
            start = time.monotonic()
            try:
                result = slot.session.call(name, args, seconds)
            except CheckLimit:
                raise
            except Exception:
                db.overhead(key, "fault_seconds", time.monotonic() - start)
                raise
            elapsed = time.monotonic() - start
            if elapsed > seconds:
                raise CheckLimit
            return result, elapsed
    except CheckLimit:
        return {"error": "Tool time limit reached", "timed_out": True}, seconds


def solve(
    db, row, actor, provider, limit, session_factory, pool=None, searches=None, search_image=None
):
    task = row["id"]
    key = "solve/" + task + "/" + actor + "/a01"
    folder = db.root / key
    plan = db.plan
    limits = plan["protocol"]["limits"]
    archive = Archive(folder / "answers", limits["answer_bytes"])
    state = db.get(key)
    if state and state["status"] == "sealed":
        return state
    budget = limits["active_seconds"]
    if not state:
        db.can_start()
        state = {
            "status": "active",
            "started_at": time.time(),
            "provider_seconds": 0.0,
            "tool_seconds": 0.0,
            "turn": 0,
            "tokens": 0,
            "input_tokens": 0,
            "tools": 0,
            "history": [],
            "pending_calls": [],
        }
        db.put(key, state)
    elif "paused_at" in state:
        state["status"] = "active"
        db.overhead(key, "paused_seconds", time.time() - state.pop("paused_at"))
        db.put(key, state)

    def left():
        return budget - (state["provider_seconds"] + state["tool_seconds"])

    def finish(reason):
        choice = archive.select()
        state.update(
            status="sealed",
            ended_at=time.time(),
            termination=reason,
            choice={k: v for k, v in choice.items() if k != "bundle"},
        )
        state.pop("history", None)
        state.pop("pending_calls", None)
        state["timing"] = elapsed_summary(
            state, db.get("overhead/" + key) or empty_overhead(), budget
        )
        atomic(folder / "run.json", state)
        db.put(key, state)
        return state

    problem = research_problem(row)
    template = "\n".join(v["text"] for v in problem["target"]).strip()
    tools = [{"type": "function", "function": t} for t in (*RESEARCH_TOOLS, SEARCH)]
    if [t["function"]["name"] for t in tools] != plan["protocol"]["public_tools"]:
        raise ValueError("Unexpected solver tools")
    search_pool = searches if searches is not None else LeanPool(1, search=True)
    if plan["mode"] == "demo":
        from .demo import SearchFixture

        search_factory = SearchFixture
    else:
        search_factory = SearchSession
    messages = [
        {"role": "system", "content": plan["solver_prompt"]},
        {"role": "user", "content": encode(problem)},
    ]
    workers = pool if pool is not None else LeanPool(1)
    owner = (folder, task, row["task_sha256"])

    def perform(call):
        seq = state["tools"] + 1
        fn = call["function"]
        name = fn["name"]
        try:
            args = json.loads(fn["arguments"])
            if not isinstance(args, dict) or (
                name == "submit_proof" and not isinstance(args.get("code"), str)
            ):
                raise ValueError("Expected object")
            if name in ("submit_research", "save_progress", "submit_proof"):
                kind = "saved" if name == "save_progress" else "submitted"
                bundle = simple(args["code"]) if name == "submit_proof" else args
                if (
                    bundle.get("task", "").strip() == template
                    and not bundle.get("progress", "").strip()
                ):
                    raise ValueError("Unchanged public template")
                answer = archive.save(kind, seq, bundle)
                return {kind: answer}
            if name == "run_python":
                if (
                    set(args) != {"code"}
                    or not isinstance(args["code"], str)
                    or not args["code"].strip()
                    or len(args["code"].encode()) > limits["search_code_bytes"]
                ):
                    raise ValueError("Expected nonempty Python code of at most 24000 bytes")
            elif name not in ("read_file", "search_mathlib", "check_lean"):
                raise ValueError("Unknown tool")
            if name == "check_lean" and isinstance(args.get("code"), str):
                if len(args["code"].encode()) > limits["answer_bytes"]:
                    raise ValueError("Candidate exceeds answer limit")
                if args["code"].strip() != template:
                    archive.save("check", seq, simple(args["code"]))
        except (ValueError, TypeError, KeyError, AttributeError) as err:
            return {"error": "Invalid arguments: " + str(err)[:200]}

        # Do not turn setup, worker or storage faults into model mistakes.
        if name == "run_python":
            result, duration = run_tool(
                db,
                key,
                search_pool,
                search_factory,
                (search_image, seq),
                name,
                args,
                min(left(), limits["search_seconds"]),
            )
            state["search_seconds"] = state.get("search_seconds", 0) + duration
            state["tool_seconds"] += duration
            atomic(
                folder / "search" / f"{seq:06d}.json",
                {"source": args["code"], "result": result, "seconds": duration},
            )
            # JSON escaping can turn 12 kB of control characters into >24 kB.
            if len(encode(result)) > 24000:
                result = {**result, "truncated": True, "output": result["output"][:3900]}
            return result
        result, duration = run_tool(
            db,
            key,
            workers,
            session_factory,
            owner,
            name,
            args,
            min(left(), limits["lean_check_seconds"]),
        )
        state["tool_seconds"] += duration
        return result

    try:
        while True:
            if left() <= 0:
                return finish("time_budget")
            if state["tools"] >= limits["tool_calls"]:
                return finish("tool_budget")
            if state["pending_calls"]:
                call = state["pending_calls"][0]
                result = perform(call)
                state["tools"] += 1
                if (
                    call["function"]["name"] in ("submit_proof", "submit_research")
                    and "submitted" in result
                ):
                    return finish("submitted")
                state["history"].append(
                    {"role": "tool", "tool_call_id": call["id"], "content": encode(result)[:24000]}
                )
                state["pending_calls"].pop(0)
                db.put(key, state)
                continue

            tokens = limits["output_tokens_total"] - state["tokens"]
            turn = state["turn"] + 1
            if tokens <= 0 or turn > limits["model_responses"]:
                return finish("response_budget")
            call_id = key + "/" + str(turn)
            request = db.known(call_id)
            if request and request[0] == "started":
                raise Pending(call_id)
            remaining = left()
            last = (
                turn == limits["model_responses"]
                or remaining <= limits["final_answer_reserved_seconds"]
                or tokens <= limits["final_answer_reserved_tokens"]
                or state["tools"] + 1 >= limits["tool_calls"]
            )
            history = state["history"]
            notice = (
                f"Remaining: {int(remaining)} active seconds, {tokens} output tokens, "
                f"{limits['tool_calls'] - state['tools']} tools."
            )
            if last:
                notice += " Final phase. Save or submit your complete research bundle now."
            prefix = messages
            if len(encode([messages, history, tools]).encode()) > limits["context_bytes"]:
                snapshot = archive.select()
                prefix = messages + [
                    {
                        "role": "user",
                        "content": "Latest preserved work: " + encode(snapshot.get("bundle", {})),
                    }
                ]
                history = []
                state["history"] = history
            payload = {
                "messages": prefix + history + [{"role": "user", "content": notice}],
                "tools": tools,
                "max_tokens": min(tokens, limits["output_tokens_per_response"]),
                "tool_choice": "auto",
            }
            if len(encode(payload).encode()) > limits["context_bytes"] + 2048 and not request:
                raise ValueError("Context cannot fit the complete latest snapshot")
            response = db.request(call_id, actor, payload, remaining, provider, limit)
            state["provider_seconds"] += response["provider_seconds"]
            message = response["message"]
            history.append(message)
            state["turn"] = turn
            state["tokens"] += response["usage"]["completion_tokens"]
            state["input_tokens"] += response["usage"]["prompt_tokens"]
            if left() <= 0:
                return finish("time_budget")
            calls = message.get("tool_calls") or []
            if calls:
                # The next checkpoint contains the response, usage and outstanding tools.
                # A fault in tool N cannot cause a paid replay or repeat tools 1..N-1.
                state["pending_calls"] = list(calls)
                db.put(key, state)
                continue
            if response["finish"] == "length" and not last:
                db.put(key, state)
                continue
            text = message.get("content") or ""
            blocks = re.findall(r"```(?:lean4?)?[ \t]*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
            if (
                not archive.select().get("bundle")
                and len(blocks) == 1
                and blocks[0].strip() != template
            ):
                archive.save("check", state["tools"] + 1, simple(blocks[0]))
            if len(blocks) > 1 and archive.select()["status"] == "no_answer":
                raise RuntimeError("Ambiguous final Lean output: inspect before scoring")
            return finish("model_stopped")
    except BaseException as exc:
        # Resume from the last committed checkpoint, not a half-processed reply.
        if not isinstance(exc, Paused):
            (db.root / "STOP").touch()
        checkpoint = db.get(key)
        if checkpoint["status"] != "sealed":
            checkpoint["status"] = "paused"
            checkpoint["paused_at"] = time.time()
            db.put(key, checkpoint)
        raise
    finally:
        if pool is None:
            workers.close()
        if searches is None:
            search_pool.close()
