"""Resumable solve loop. Provider and public worker have disjoint workspaces."""

import json
import re
import time
import uuid

from harness.lean_tasks.eval_driver import Worker

from .answers import RESEARCH_TOOLS, Archive, atomic, encode, simple
from .release import research_problem
from .state import Pending


class PublicSession:
    def __init__(self, deployment, folder, task, task_hash):
        root = folder / "public" / uuid.uuid4().hex
        root.mkdir(parents=True)
        self.worker = Worker(deployment, root)
        try:
            reply = self.worker.call({"op": "select", "task": task})["result"]
            if reply["task_sha256"] != task_hash:
                raise ValueError("Different public packet")
        except Exception:
            self.worker.close()
            raise

    def call(self, name, args, seconds):
        r = self.worker.call(
            {"op": "tool", "name": name, "arguments": args}, timeout=min(650, seconds)
        )
        if "error" in r:
            if r["error"].get("type") == "ValueError":
                return {"error": "Invalid tool arguments"}
            raise RuntimeError("Public Lean worker failed")
        return r["result"]

    def close(self):
        self.worker.close()


def solve(db, row, actor, provider, limit, session_factory):
    task = row["id"]
    key = "solve/" + task + "/" + actor + "/a01"
    folder = db.root / key
    plan = db.plan
    limits = plan["protocol"]["limits"]
    archive = Archive(folder / "answers", limits["answer_bytes"])
    state = db.get(key)
    if state and state["status"] == "sealed":
        return state
    if not state:
        db.can_start()
    problem = research_problem(row)
    template = "\n".join(v["text"] for v in problem["target"]).strip()
    tools = [{"type": "function", "function": t} for t in RESEARCH_TOOLS]
    messages = [
        {"role": "system", "content": plan["solver_prompt"]},
        {"role": "user", "content": encode(problem)},
    ]
    # No private receipts or other players' files are mounted in the public container.
    public = session_factory(folder, task, row["task_sha256"])
    try:
        if not state:
            state = {
                "status": "active",
                "deadline": time.time() + limits["wall_seconds"],
                "turn": 0,
                "tokens": 0,
                "input_tokens": 0,
                "tools": 0,
                "history": [],
            }
            db.put(key, state)

        def finish(reason):
            choice = archive.select()
            state.update(
                status="sealed",
                termination=reason,
                choice={k: v for k, v in choice.items() if k != "bundle"},
            )
            state.pop("history", None)
            atomic(folder / "run.json", state)
            db.put(key, state)
            return state

        while state["turn"] < limits["model_responses"]:
            left = state["deadline"] - time.time()
            tokens = limits["output_tokens_total"] - state["tokens"]
            turn = state["turn"] + 1
            call_id = key + "/" + str(turn)
            request = db.known(call_id)
            if request and request[0] == "started":
                raise Pending(call_id)
            if not request and (left <= 0 or tokens <= 0 or state["tools"] >= limits["tool_calls"]):
                return finish("budget")
            last = (
                turn == limits["model_responses"]
                or left <= limits["final_answer_reserved_seconds"]
                or tokens <= limits["final_answer_reserved_tokens"]
                or state["tools"] + 1 >= limits["tool_calls"]
            )
            history = state["history"]
            notice = f"Remaining: {int(left)} seconds, {tokens} output tokens, {limits['tool_calls'] - state['tools']} tools."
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
            response = db.request(call_id, actor, payload, max(1, left), provider, limit)
            message = response["message"]
            history.append(message)
            state["turn"] = turn
            state["tokens"] += response["usage"]["completion_tokens"]
            state["input_tokens"] += response["usage"]["prompt_tokens"]
            if response["received_at"] > state["deadline"]:
                return finish("deadline")
            calls = message.get("tool_calls") or []
            if not calls:
                if response["finish"] == "length" and not last:
                    db.put(key, state)
                    continue
                # Preserve a single fenced final Lean answer as a fallback only.
                text = message.get("content") or ""
                blocks = re.findall(
                    r"```(?:lean4?)?[ \t]*\n(.*?)```", text, re.DOTALL | re.IGNORECASE
                )
                if (
                    not archive.select().get("bundle")
                    and len(blocks) == 1
                    and blocks[0].strip() != template
                ):
                    archive.save("check", state["tools"] + 1, simple(blocks[0]))
                if len(blocks) > 1 and archive.select()["status"] == "no_answer":
                    raise RuntimeError("Ambiguous final Lean output: inspect before scoring")
                return finish("model_stopped")
            for call in calls:
                if state["tools"] >= limits["tool_calls"]:
                    return finish("tool_budget")
                state["tools"] += 1
                fn = call["function"]
                name = fn["name"]
                seq = state["tools"]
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
                        if kind == "submitted":
                            return finish("submitted")
                        result = {"saved": answer}
                    elif name in ("read_file", "search_mathlib", "check_lean"):
                        if name == "check_lean" and isinstance(args.get("code"), str):
                            if len(args["code"].encode()) > limits["answer_bytes"]:
                                raise ValueError("Candidate exceeds answer limit")
                            if args["code"].strip() != template:
                                archive.save("check", seq, simple(args["code"]))
                        result = public.call(name, args, max(1, state["deadline"] - time.time()))
                    else:
                        raise ValueError("Unknown tool")
                except (ValueError, TypeError, KeyError) as err:
                    result = {"error": "Invalid arguments: " + str(err)[:200]}
                history.append(
                    {"role": "tool", "tool_call_id": call["id"], "content": encode(result)[:24000]}
                )
            db.put(key, state)
        return finish("response_budget")
    finally:
        public.close()
