"""Validate scores and check every evidence reference against this one packet."""
import json
import re

from jsonschema import Draft202012Validator

from .prepare import HERE

SCHEMA = json.loads((HERE / "judge-output.schema.json").read_text())
VALIDATOR = Draft202012Validator(SCHEMA)
CRITERIA = ("insight", "progress", "formal", "quality")


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate_key")
    return dict(pairs)


def validate(content, packet):
    try:
        review = json.loads(content, object_pairs_hook=unique)
    except json.JSONDecodeError:
        raise ValueError("invalid_json") from None
    if not VALIDATOR.is_valid(review):
        raise ValueError("schema")
    bounds = dict(C=len(packet["candidate"]), T=len(packet["target"]),
                  D=len(packet["checks"]["diagnostics"]))
    for key in (*CRITERIA, "gap"):
        for ref in review[key]["evidence"]:
            if ref.startswith("checks."):
                if ref[7:] not in packet["checks"]:
                    raise ValueError("unknown_check")
                continue
            m = re.fullmatch(r"([CTD])(\d+)(?:-[CT](\d+))?", ref)
            if not m or not 1 <= int(m[2]) <= int(m[3] or m[2]) <= bounds[m[1]]:
                raise ValueError("invalid_reference")
    return review
