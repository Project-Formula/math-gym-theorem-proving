"""Shared Lean source and receipt helpers carried over from Math Gym."""
import hashlib
import json
import re
from pathlib import Path


def strip_comments(text):
    """Keep line breaks; handle nested Lean comments, line comments and strings."""
    out, i, depth, quoted = [], 0, 0, False
    while i < len(text):
        pair = text[i:i+2]
        if depth:
            if pair == "/-": depth += 1; i += 2
            elif pair == "-/": depth -= 1; i += 2
            else: out.append("\n" if text[i] == "\n" else " "); i += 1
        elif quoted:
            if text[i] == "\\" and i + 1 < len(text): out.extend("  "); i += 2
            else:
                if text[i] == '"': quoted = False
                out.append("\n" if text[i] == "\n" else " "); i += 1
        elif pair == "/-": depth = 1; i += 2
        elif pair == "--":
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
        elif text[i] == '"': quoted = True; out.append(" "); i += 1
        else: out.append(text[i]); i += 1
    if depth or quoted:
        raise ValueError("unterminated Lean comment or string")
    return "".join(out)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def split_header(text: str) -> tuple[str, str]:
    """Keep the exact import header outside the generated namespace."""
    cleaned = strip_comments(text).splitlines()
    positions = [i for i, line in enumerate(cleaned)
                 if re.match(r"\s*(?:(?:public|private)\s+)?import\s+", line)]
    if not positions:
        raise ValueError("pilot requires an explicit import header")
    lines = text.splitlines(keepends=True)
    end = positions[-1] + 1
    return "".join(lines[:end]), "".join(lines[end:])
