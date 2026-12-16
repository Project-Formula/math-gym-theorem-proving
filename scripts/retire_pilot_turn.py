"""Retire one irrecoverably truncated pilot solver response without replay or refund."""

import argparse
import os
import sqlite3
from pathlib import Path

from harness.campaign.answers import encode
from harness.campaign.campaign import opened
from harness.campaign.pilot import SUITE, TASK


def retire(db, request_digest):
    key = f"solve/{TASK}/deepseek/a01"
    state = db.get(key)
    stop = db.root / "STOP"
    if (
        db.plan["protocol"]["suite"] != SUITE
        or db.plan["actors"] != ["deepseek"]
        or not state
        or state["status"] != "paused"
        or state["pending_calls"]
        or db.get("inventory") is not None
        or not stop.is_file()
        or stop.is_symlink()
        or stop.stat().st_size
        or abs(stop.stat().st_mtime - state["paused_at"]) > 2
    ):
        raise ValueError("Expected an auto-paused single pilot solver")
    turn = state["turn"] + 1
    k = f"{key}/{turn}"
    error = db.get("dispatch_error/" + k)
    unanswered = db.db.execute(
        "SELECT k,actor,request,cost FROM calls WHERE state='started'"
    ).fetchall()
    if error != {"status": "unresolved", "type": "IncompleteRead"} or unanswered != [
        (k, "deepseek", request_digest, db.plan["ceilings"]["deepseek"])
    ]:
        raise ValueError("Expected a single truncated response with matching request digest")
    backup = db.root / f"before-retirement-{turn}.sqlite"
    with backup.open("xb"):
        pass
    copy = sqlite3.connect(backup)
    try:
        db.db.backup(copy)
    finally:
        copy.close()
    # There is no reconstructable assistant message. Skip this number permanently.
    # The original claim and its full reservation remain. Never create a receipt.
    state["turn"] = turn
    state.setdefault("lost_turns", []).append(
        {
            "turn": turn,
            "request_digest": request_digest,
            "billing": "unknown_full_reservation",
            "reason": "IncompleteRead",
            "local_tools_executed": False,
        }
    )
    state["history"].append(
        {
            "role": "user",
            "content": f"Turn {turn} ended in a transport failure. That reply was lost. No tools from it ran. Continue from the recorded work.",
        }
    )
    with db.db:
        updated = db.db.execute(
            "UPDATE calls SET state='lost' WHERE k=? AND request=? AND state='started'",
            (k, request_digest),
        )
        if updated.rowcount != 1:
            raise ValueError("Claim changed")
        db.db.execute("UPDATE records SET v=? WHERE k=?", (encode(state), key))
        db.log(k, "lost_no_replay_full_reservation")
    # Leave STOP in place until the operator restarts the solver separately.
    return backup


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--request-digest", required=True)
    args = parser.parse_args()
    with opened(args.directory.resolve()) as db:
        print("Retired one incomplete turn. Backup:", retire(db, args.request_digest))


if __name__ == "__main__":
    main()
