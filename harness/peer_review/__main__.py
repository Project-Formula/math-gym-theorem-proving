import argparse
import json
from pathlib import Path

from .prepare import HERE
from .run import locked_run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "run", "report", "follow"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--config", type=Path, default=HERE / "pilot.json")
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--retry-invalid", action="store_true")
    args = parser.parse_args()
    if args.action in ("report", "follow"):
        from .report import follow, report
        (report if args.action == "report" else follow)(args.directory)
        return
    if args.action == "run" and (not args.adapter or not args.limit):
        parser.error("run requires --adapter and --limit")
    config = json.loads(args.config.read_text())
    locked_run(args.directory, config, args.adapter if args.action == "run" else None,
               args.limit, args.retry_invalid)
    if args.action == "run":
        from .report import report
        results = report(args.directory)
        if any(not j["ranking"] for j in results["judges"].values()):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
