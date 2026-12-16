"""Synthetic fixtures to exercise orchestration. No Docker, model, or credentials."""

import json

from harness.lean_tasks.source import sha
from harness.peer_review.validate import CRITERIA

from .answers import simple


class Session:
    def __init__(self, *args):
        pass

    def call(self, *args):
        return {"compiled": False, "diagnostics": "simulation"}

    def close(self):
        pass


def fixture(actor, body, timeout):
    msg = {"role": "assistant", "content": ""}
    if "tools" in body:
        if not any(m["role"] == "assistant" for m in body["messages"]) and actor != "minimax":
            args = simple("import Foundation\ntheorem Simulation.exampleOne : True := by trivial")
            name = "submit_research" if actor == "gpt" else "save_progress"
            if actor == "gemini":
                args["progress"] = args["task"]
                args["task"] = ""
                args["claims"] = [
                    {
                        "name": "Simulation.exampleOne",
                        "assumptions": "none",
                        "relevance": "test fixture",
                        "gap": "original goal",
                    }
                ]
            msg["tool_calls"] = [
                {
                    "id": "example",
                    "type": "function",
                    "function": {"name": name, "arguments": json.dumps(args)},
                }
            ]
            # Drive the same local queue as real runs without launching a worker.
            msg["tool_calls"].insert(
                0,
                {
                    "id": "offline_check",
                    "type": "function",
                    "function": {
                        "name": "check_lean",
                        "arguments": json.dumps({"code": args["progress"] or args["task"]}),
                    },
                },
            )
    else:
        check = (
            "checks.progress_compiled"
            if "progress_compiled" in body["messages"][1]["content"]
            else "checks.task_compiled"
        )
        out = {
            "obstacle": "fixture",
            "contribution": "simulation only",
            "uncertainty": [],
            "gap": {"kind": "unknown", "description": "fixture", "evidence": ["T1"]},
        }
        for k in CRITERIA:
            out[k] = {"score": 2, "evidence": ["C2", check], "reason": "synthetic transport test"}
        msg["content"] = json.dumps(out)
    return {
        "message": msg,
        "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        "returned": "simulated",
        "finish": "stop",
    }


def offline_audit(items):
    return [
        {
            k: {
                "source_sha256": sha(b[k].encode()),
                "compiled": False,
                "diagnostics": "simulation only",
                "declarations": [],
            }
            for k in ("task", "progress")
            if b[k].strip()
        }
        for t, b in items
    ]
