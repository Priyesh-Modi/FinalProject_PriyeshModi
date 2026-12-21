#!/usr/bin/env python3
"""Ask many questions of one registered library, from a text file (one question per line), without the `pinned-docs` command.

  .venv/bin/python scripts/ask_many.py --lib flask --questions my_questions.txt
  .venv/bin/python scripts/ask_many.py --lib flask --questions my_questions.txt --model-cmd "ollama run llama3"

The model is `claude -p` by default. --model-cmd takes ANY command that reads the prompt on stdin and prints the reply on stdout
(for example a local model); the quote checker works the same on whatever it returns. Only `claude -p` was used to validate this project:
how good another model's answers are has NOT been measured. Every run is logged to RUN_LOG.md and saved under output/runs/."""
import argparse, datetime, json, shlex, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.agent import Agent
from pinned_docs.models import ClaudeCLI, ModelError
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_snapshot


class CommandModel:
    """Any shell command as the model: prompt on stdin, reply on stdout. Environment variables ending in _API_KEY are not passed on."""
    def __init__(self, cmd: str, timeout: int = 300): self.cmd, self.timeout = shlex.split(cmd), timeout
    def __call__(self, prompt: str) -> str:
        import os
        env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY")}
        try: r = subprocess.run(self.cmd, input=prompt, capture_output=True, text=True, timeout=self.timeout, env=env)
        except (OSError, subprocess.TimeoutExpired) as e: raise ModelError(f"model command failed to run: {e}")
        if r.returncode != 0: raise ModelError(f"model command exit {r.returncode}: {r.stderr.strip()[:300]}")
        return r.stdout


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lib", required=True, help="a registered library name (see data/snapshots)"); ap.add_argument("--questions", required=True, help="text file, one question per line")
    ap.add_argument("--model-cmd", help="a command that reads the prompt on stdin and prints the reply (default: claude -p)"); ap.add_argument("--k", type=int, default=6)
    a = ap.parse_args(argv)
    lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
    if a.lib not in lock: print(f"ERROR: {a.lib!r} is not registered; registered: {', '.join(sorted(lock))}", file=sys.stderr); return 2
    L = lock[a.lib]; snap = ROOT / "data/snapshots" / a.lib
    if not snap.exists(): print(f"ERROR: no snapshot at {snap}; run `.venv/bin/pinned-docs add {L['repo']}` first (internet)", file=sys.stderr); return 2
    pages = load_snapshot(snap, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst", ".adoc", ".asciidoc"])))
    model = CommandModel(a.model_cmd) if a.model_cmd else ClaudeCLI()
    agent = Agent(a.lib, L["tag"], pages, model, k=a.k, refusal_retry_k=20)
    qs = [q.strip() for q in open(a.questions, encoding="utf-8") if q.strip() and not q.startswith("#")]
    out, counts = [], {}
    for q in qs:
        r = agent.ask(q); r["date"] = datetime.datetime.now().isoformat(timespec="seconds"); out.append(r); counts[r["status"]] = counts.get(r["status"], 0) + 1
        print(f"\n[{r['status']}] {q}")
        ans = r.get("answer") or {}
        if r["status"] == "QUOTES_FOUND":
            for c in ans["claims"]: print(f"- {c['text']}\n    > {c['quote']}\n    ({c['source']})")
            if ans.get("code"): print("code (not run):\n" + ans["code"])
        elif r["status"] == "REFUSED": print(ans.get("refusal", ""))
        elif r["status"] == "REJECTED": print("quotes failed the check twice; withheld:", *r["attempts"][-1]["failures"], sep="\n - ")
        elif r["status"] in ("ERROR", "NO_CONTEXT"): print(r.get("error") or r.get("reason") or "")
    f = ROOT / "output/runs" / f"{datetime.datetime.now().strftime('%Y-%m-%dT%H%M%S')}-{a.lib}-batch.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(out, indent=2))
    log_run(f"scripts/ask_many.py --lib {a.lib} ({len(qs)} questions)", f"statuses {counts}; record `{f.relative_to(ROOT)}`")
    print(f"\n{len(qs)} question(s): {counts}; record: {f.relative_to(ROOT)}")
    return 0


if __name__ == "__main__": sys.exit(main())
