"""Strict model identities. A configured URL alone never enables billable calls."""

import os
import re

from harness.lean_tasks.eval_driver import request_model, validate_model

ROUTES = {
    "gpt": "relay",
    "gemini": "relay",
    "deepseek": "official",
    "kimi": "official",
    "minimax": "official",
}


def check_profiles(config, *, pilot=False):
    routes = {"deepseek": "official"} if pilot else ROUTES
    if set(config) != set(routes):
        raise ValueError("Unexpected routes for this suite")
    for name, route in routes.items():
        record = config[name]
        if set(record) != {"route", "profile", "max_request_micros"} or record["route"] != route:
            raise ValueError("Wrong route for " + name)
        if type(record["max_request_micros"]) is not int or record["max_request_micros"] <= 0:
            raise ValueError("Set a conservative per-request cost ceiling for " + name)
        p = validate_model(record["profile"])
        if pilot and (
            p.get("base_url") != "https://api.deepseek.com"
            or p["provider"] != "openai_chat"
            or p["model"] != "deepseek-v4-pro"
        ):
            raise ValueError("Pilot requires official DeepSeek V4 Pro")
        if not re.fullmatch(r"[A-Za-z0-9._:/-]+", p["model"]):
            raise ValueError("Use an exact model ID")
    if len({p["profile"]["model"] for p in config.values()}) != len(routes):
        raise ValueError("Duplicate model ID")


class Router:
    def __init__(self, profiles, *, allow_paid=False, pilot=False):
        if allow_paid is not True:
            raise PermissionError("Paid dispatch disabled")
        check_profiles(profiles, pilot=pilot)
        self.profiles = profiles
        if not all(os.environ.get(r["profile"]["api_key_env"]) for r in profiles.values()):
            raise ValueError("Provider configuration incomplete")

    def __call__(self, name, body, timeout):
        p = self.profiles[name]["profile"]
        payload = {**p.get("request_fields", {}), **body, "model": p["model"], "stream": False}
        payload["max_tokens"] = min(
            body["max_tokens"], p.get("max_output_tokens_per_response", 65536)
        )
        response = request_model(p, payload, os.environ[p["api_key_env"]], timeout)
        if response.get("model") != p["model"]:
            raise RuntimeError("Unconfirmed model identity. Reconcile before resuming.")
        usage = response.get("usage", {})
        if any(
            type(usage.get(k)) != int or usage[k] < 0
            for k in ("prompt_tokens", "completion_tokens")
        ):
            raise RuntimeError("No auditable usage")
        if usage["completion_tokens"] > payload["max_tokens"]:
            raise RuntimeError("Token budget exceeded")
        first = response["choices"][0]
        m = first["message"]
        if m.get("role") != "assistant":
            raise RuntimeError("Invalid provider response")
        return {
            "message": m,
            "usage": usage,
            "returned": response["model"],
            "finish": first["finish_reason"],
            "request_id": response.get("id"),
        }
