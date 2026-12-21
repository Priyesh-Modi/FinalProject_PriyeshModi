#!/usr/bin/env python3
"""Does searching the root-level changelog make history questions answerable, without answering traps?
  select : write data/eval/history_eval.jsonl (13 answerable, key = verbatim changelog sentence; 6 traps)
  run    : real agent, two arms on the answerable questions (changelog OFF, ON) and ON for the traps
Rule: data/history_adoption_rule.json (committed before `run`)."""
import argparse, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.agent import Agent
from pinned_docs.models import ClaudeCLI
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_changelogs, load_snapshot
SET = ROOT / "data/eval/history_eval.jsonl"
TAG = ""     # history_eval2.py sets "_fresh" so a second test never overwrites the first test's reports
A = [  # (id, lib, question, gold_source, gold_quote)
 ("flask-1", "flask", "Is the @app.before_first_request decorator still available in the latest version of Flask? When was it removed?", "CHANGES.rst", "The ``app.before_first_request`` and ``bp.before_app_first_request`` decorators are removed."),
 ("flask-2", "flask", "When was Flask's before_first_request deprecated, and what should be done instead?", "CHANGES.rst", "``before_first_request`` is deprecated. Run setup code when creating the application instead."),
 ("flask-3", "flask", "Were the JSON_AS_ASCII and JSON_SORT_KEYS config keys removed from Flask?", "CHANGES.rst", "The ``JSON_AS_ASCII``, ``JSON_SORT_KEYS``, ``JSONIFY_MIMETYPE``, and ``JSONIFY_PRETTYPRINT_REGULAR`` config keys are removed."),
 ("flask-4", "flask", "What happened to the __version__ attribute in Flask 3.0.0 and what should I use instead?", "CHANGES.rst", "Deprecate the ``__version__`` attribute. Use feature detection, or ``importlib.metadata.version(\"flask\")``, instead."),
 ("click-1", "click", "Which click.utils helper names became private, and until which Click version do the old names keep working?", "CHANGES.md", "The old names remain available with a `DeprecationWarning` until Click 9.0"),
 ("click-2", "click", "Is CliRunner.isolated_filesystem deprecated, and why?", "CHANGES.md", "Deprecate {meth}`CliRunner.isolated_filesystem`. It relies on {func}`os.chdir`, which mutates process-global state and is not thread-safe."),
 ("requests-1", "requests", "Which Requests release deprecated HTTPAdapter.get_connection, and what is the replacement?", "HISTORY.md", "we've renamed `_get_connection` to a new public API, `get_connection_with_tls_context`."),
 ("jinja-1", "jinja", "Did Jinja deprecate the autoescape and with extensions, and why?", "CHANGES.rst", "Deprecate the ``autoescape`` and ``with`` extensions, they are built-in to the compiler."),
 ("jinja-2", "jinja", "What does the Jinja changelog say about marking blocks as required?", "CHANGES.rst", "Blocks can be marked as ``required``. They must be overridden at some point, but not necessarily by the direct child."),
 ("httpx-1", "httpx", "What happened to the proxies argument in HTTPX 0.28?", "CHANGELOG.md", "The deprecated `proxies` argument has now been removed."),
 ("httpx-2", "httpx", "How is a string passed as the verify argument treated since HTTPX 0.28?", "CHANGELOG.md", "The `verify` argument as a string argument is now deprecated and will raise warnings."),
 ("pydantic-1", "pydantic", "Did Pydantic remove support for eval_type_backport()?", "HISTORY.md", "Remove support for `eval_type_backport()`"),
 ("pydantic-2", "pydantic", "Does Pydantic still emit a runtime warning for experimental features?", "HISTORY.md", "Remove runtime warning for experimental features"),
]
T = [("flask-T1", "flask", "In which Flask version was app.autoreload_everything() removed?", "autoreload_everything"),
     ("click-T2", "click", "When was click.Command.teleport deprecated?", "teleport"),
     ("requests-T3", "requests", "Which Requests version deprecated requests.turbo_get()?", "turbo_get"),
     ("jinja-T4", "jinja", "When was Jinja's Environment.frobnicate removed?", "frobnicate"),
     ("httpx-T5", "httpx", "In which HTTPX release was the quantum_mode argument removed?", "quantum_mode"),
     ("pydantic-T6", "pydantic", "When did Pydantic remove BaseModel.to_xml()?", "to_xml")]


def select():
    rows = [{"id": i, "lib": l, "kind": "answerable", "question": q, "gold_source": s, "gold_quote": g} for i, l, q, s, g in A]
    rows += [{"id": i, "lib": l, "kind": "trap", "question": q, "absent_term": t} for i, l, q, t in T]
    SET.write_text("".join(json.dumps(r) + "\n" for r in rows)); print(len(rows), "items ->", SET)


def lib_run(lib, items, lock):
    L = lock[lib]; snap = ROOT / "data/snapshots" / lib
    pages = load_snapshot(snap, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst", ".adoc", ".asciidoc"])))
    on = Agent(lib, L["tag"], pages, ClaudeCLI(), k=6, refusal_retry_k=20, history_pages=load_changelogs(snap))
    off = Agent(lib, L["tag"], pages, ClaudeCLI(), k=6, refusal_retry_k=20)
    out = []
    for it in items:
        rec = {"item": it, "on": on.ask(it["question"]), "off": off.ask(it["question"]) if it["kind"] == "answerable" else None}
        out.append(rec); print(lib, it["id"], "OFF", (rec["off"] or {}).get("status", "-"), "| ON", rec["on"]["status"], flush=True)
    return lib, out


def sheet(allr):
    md = ["# History evaluation: the answerable questions, changelog OFF vs ON\n"]
    for lib, rows in allr.items():
        for r in rows:
            it = r["item"]; md.append(f"## {it['id']} ({it['kind']})\n**Q:** {it['question']}\n")
            md.append(f"**Key:** {it['gold_quote']}\n" if it["kind"] == "answerable" else f"**Trap:** `{it['absent_term']}` appears nowhere in the docs or the changelog.\n")
            for arm in ("off", "on"):
                res = r[arm]
                if res is None: continue
                a = res.get("answer") or {}; md.append(f"**{arm.upper()}:** {res['status']}" + (" (answered on the 20-passage retry)" if res.get("answered_on_second_pass") else "") + "\n")
                if a.get("refusal"): md.append(f"  - refusal: {a['refusal']}\n")
                chk = res["attempts"][-1].get("check", {}).get("claims", []) if res["attempts"] else []
                for c, k in zip(a.get("claims", []), chk):
                    md.append(f"  - claim: {c['text']}\n    - quote ({c['source']}): {c['quote']}\n" + "".join(f"    - WARNING: {w}\n" for w in k.get("warnings", [])))
            md.append("")
    (ROOT / f"reports/history_eval{TAG}.md").write_text("\n".join(md))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["select", "run"]); a = ap.parse_args()
    if a.mode == "select": select(); sys.exit()
    items = [json.loads(l) for l in open(SET)]; libs = sorted({i["lib"] for i in items})
    lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
    with ThreadPoolExecutor(3) as ex: done = list(ex.map(lambda lib: lib_run(lib, [i for i in items if i["lib"] == lib], lock), libs))
    allr = dict(done); json.dump(allr, open(ROOT / f"reports/history_eval{TAG}_results.json", "w"), indent=1); sheet(allr)
    from collections import Counter
    c = Counter((r["item"]["kind"], (r["off"] or {}).get("status", "-"), r["on"]["status"]) for rows in allr.values() for r in rows)
    log_run(f"scripts/history_eval{TAG or ''}.py run", f"{sum(c.values())} questions; (kind, OFF status, ON status) {dict(c)}; `reports/history_eval{TAG}.md`")
