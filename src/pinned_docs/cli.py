from __future__ import annotations

import argparse
import json
import sys

from .quotes import check_answer
from .snapshot import SnapshotError, load_snapshot, manifest


def _ask(a) -> int:
    import datetime, pathlib
    from .agent import Agent
    from .models import ClaudeCLI, Replay
    root = pathlib.Path(__file__).resolve().parents[2]
    lock = {l["name"]: l for l in json.load(open(root / "data/libraries.lock.json"))["libraries"]}
    if a.lib not in lock:
        print(f"ERROR: unknown library {a.lib!r}; known: {', '.join(sorted(lock))}", file=sys.stderr); return 2
    lib = lock[a.lib]
    pages = load_snapshot(root / "data/snapshots" / a.lib, lib["docs"], tuple(lib.get("suffixes", [".md", ".mdx", ".rst"])))
    model = Replay(a.replay) if a.replay else ClaudeCLI(a.model)
    res = Agent(a.lib, lib["tag"], pages, model).ask(a.question)
    res["snapshot"] = lib["manifest"]; res["model"] = "replay" if a.replay else (a.model or "claude -p default")
    res["date"] = datetime.datetime.now().isoformat(timespec="seconds")
    out = root / "output/runs"; out.mkdir(parents=True, exist_ok=True)
    f = out / f"{res['date'].replace(':','')}-{a.lib}.json"; f.write_text(json.dumps(res, indent=2))
    with open(root / "RUN_LOG.md", "a") as log:
        log.write(f"| {res['date']} | `ask --lib {a.lib}` {a.question[:60]!r} ({res['model']}) | {res['status']}; record `{f.relative_to(root)}` |\n")
    if a.json: print(json.dumps(res, indent=2))
    else:
        print(f"[{res['status']}] {a.lib} {lib['tag']}  (record: {f.relative_to(root)})")
        ans = res.get("answer") or {}
        if res["status"] == "VERIFIED":
            chk = res["attempts"][-1]["check"]["claims"]
            for c, k in zip(ans["claims"], chk):
                h = k.get("context", "")
                print(f"- {c['text']}\n    > {c['quote']}\n    ({c['source']})")
                if h: print(f"    table header (found by the checker): {h}")
                for w in k.get("warnings", []): print(f"    WARNING: {w}")
            if ans.get("code"): print("\ncode (NOT yet run-checked):\n" + ans["code"])
        elif res["status"] == "REFUSED": print(ans["refusal"])
        elif res["status"] == "REJECTED":
            print("The model's answer failed the quote check twice, so it is not shown as an answer:")
            for x in res["attempts"][-1]["failures"]: print(" -", x)
        elif res["status"] == "ERROR": print(res["error"])
    return 0 if res["status"] in ("VERIFIED", "REFUSED") else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pinned-docs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("manifest", help="describe a docs snapshot")
    m.add_argument("snapshot")
    m.add_argument("--docs-subdir", default="docs")
    m.add_argument("--suffixes", default=".md,.mdx,.rst", help="comma-separated")
    c = sub.add_parser("check-quotes", help="verify an answer's quotes against a snapshot")
    c.add_argument("answer_json")
    c.add_argument("--snapshot", required=True)
    c.add_argument("--docs-subdir", default="docs")
    c.add_argument("--suffixes", default=".md,.mdx,.rst", help="comma-separated")
    q = sub.add_parser("ask", help="answer a question from a pinned snapshot, with checked quotes")
    q.add_argument("question")
    q.add_argument("--lib", required=True, help="name in data/libraries.lock.json")
    q.add_argument("--replay", help="recorded replies JSON (offline; no model)")
    q.add_argument("--model", help="model name passed to claude -p")
    q.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "manifest":
            print(json.dumps(manifest(a.snapshot, a.docs_subdir, tuple(a.suffixes.split(","))), indent=2))
            return 0
        if a.cmd == "ask":
            return _ask(a)
        pages = load_snapshot(a.snapshot, a.docs_subdir, tuple(a.suffixes.split(",")))
        with open(a.answer_json, encoding="utf-8") as f:
            report = check_answer(json.load(f), pages)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    except (SnapshotError, OSError, json.JSONDecodeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
