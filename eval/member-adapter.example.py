"""Member adapter template: one canonical request in, one canonical response out.

Implement the native official API or relay call here. Preserve the supplied
system/user content, tools, tool results and opaque provider state. Keep real
credentials in the environment; never include authorization headers in output.
"""
import json
import os
import sys


def complete(request, api_key):
    # Translate the canonical Chat Completions envelope to your provider's API.
    # Normalize the provider reply back to this shape:
    # {
    #   "model": "actual-returned-model-id",
    #   "choices": [{"finish_reason": "stop|tool_calls|length", "message": {
    #     "role": "assistant", "content": "final text or null",
    #     "tool_calls": [{"id": "...", "type": "function", "function": {
    #       "name": "read_file", "arguments": "{...}"}}],
    #     "provider_state": {"opaque round-trip provider fields": "..."}
    #   }}],
    #   "usage": {"completion_tokens": 123, "prompt_tokens": 456}
    # }
    # The counts must be real provider usage, including reported reasoning;
    # never invent missing usage. Persist native reasoning/signature blocks in
    # message.provider_state so the next request can replay them unchanged.
    raise NotImplementedError('Implement the member-specific model interface')


if __name__ == '__main__':
    result = complete(json.load(sys.stdin), os.environ['LEAN_EVAL_API_KEY'])
    json.dump(result, sys.stdout, ensure_ascii=False)
