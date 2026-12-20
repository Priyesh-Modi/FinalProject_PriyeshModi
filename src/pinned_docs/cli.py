from __future__ import annotations

import argparse
import json
import sys

from .quotes import check_answer
from .snapshot import SnapshotError, load_snapshot, manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pinned-docs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("manifest", help="describe a docs snapshot")
    m.add_argument("snapshot")
    c = sub.add_parser("check-quotes", help="verify an answer's quotes against a snapshot")
    c.add_argument("answer_json")
    c.add_argument("--snapshot", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "manifest":
            print(json.dumps(manifest(a.snapshot), indent=2))
            return 0
        pages = load_snapshot(a.snapshot)
        with open(a.answer_json, encoding="utf-8") as f:
            report = check_answer(json.load(f), pages)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    except (SnapshotError, OSError, json.JSONDecodeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
