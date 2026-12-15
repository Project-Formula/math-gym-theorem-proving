"""Example for Chat Completions endpoints that implement high thinking mode.

Use a provider-specific adapter for other request formats. Never pass model
thought traces, auth headers, provider exceptions or a tool call to the runner.
"""
import http.client
import json
import os
import ssl
import sys
from urllib.parse import urlsplit


def main(request):
    prefix = "PEER_" + request["judge"].upper()
    endpoint = urlsplit(os.environ[prefix + "_URL"])
    if endpoint.scheme != "https" or not endpoint.hostname or endpoint.username or endpoint.query:
        raise ValueError("Use an HTTPS endpoint without embedded credentials")
    key = os.environ[prefix + "_KEY"]
    body = dict(model=request["model"], stream=False, max_tokens=request["max_tokens"],
                reasoning_effort=request["effort"], thinking={"type": "enabled"},
                messages=[dict(role=k, content=request[k]) for k in ("system", "user")])
    conn = http.client.HTTPSConnection(endpoint.hostname, endpoint.port,
                                       timeout=request["timeout_seconds"],
                                       context=ssl.create_default_context())
    meta = dict(model=request["model"], effort=request["effort"],
                max_tokens=request["max_tokens"], valid_transport=False)
    try:
        conn.request("POST", endpoint.path, json.dumps(body).encode(),
                     {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = conn.getresponse()
        meta["http"] = response.status
        if response.status != 200:
            return {"meta": meta, "content": ""}
        data = json.loads(response.read(4_000_000))
    finally:
        conn.close()
    choice, = data["choices"]
    usage = data.get("usage") or {}
    message = choice["message"]
    meta.update(returned=data["model"], finish=choice["finish_reason"],
                valid_transport=not message.get("tool_calls") and not data.get("error"))
    meta["in"] = usage.get("prompt_tokens")
    meta["out"] = usage.get("completion_tokens")
    return {"meta": meta, "content": message.get("content") or ""}


if __name__ == "__main__":
    json.dump(main(json.load(sys.stdin)), sys.stdout, ensure_ascii=False)
