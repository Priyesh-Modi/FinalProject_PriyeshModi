#!/usr/bin/env python3
"""A SECOND, fresh history test (questions not seen in the first). Same machinery as history_eval.py.
  build : verify every key sentence is in its changelog and every trap term is in neither the docs nor the changelog; write data/eval/history_eval_fresh.jsonl
  run   : real agent, changelog OFF vs ON (answerable) and ON (traps)       Rule: data/history_adoption_rule_fresh.json"""
import argparse, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import history_eval as h
ROOT = h.ROOT
h.SET = ROOT / "data/eval/history_eval_fresh.jsonl"; h.TAG = "_fresh"
h.A = [  # (id, lib, question, gold_source, gold_quote): lines drawn by seed 'history-fresh-2026-12-20' from changelogs, self-contained ones kept
 ("attrs-1", "attrs", "Is the attrs.validators.provides validator deprecated, and when will it be removed?", "CHANGELOG.md", "The support for *zope-interface* via the `attrs.validators.provides` validator is now deprecated and will be removed in, or after, April 2024."),
 ("attrs-2", "attrs", "What is attr.assoc() deprecated in favor of?", "CHANGELOG.md", "`attr.assoc()` is now deprecated in favor of `attr.evolve()` and will stop working in 2018."),
 ("rich-1", "rich", "Was the height parameter of Rich's Layout class removed?", "CHANGELOG.md", "Remove unused height parameter in `Layout` class"),
 ("poetry-1", "poetry", "What happened to poetry install --sync?", "CHANGELOG.md", "Deprecate `poetry install --sync` in favor of `poetry sync`"),
 ("werkzeug-1", "werkzeug", "Is the werkzeug.server.shutdown function of the development server deprecated?", "CHANGES.rst", "Deprecate the ``environ[\"werkzeug.server.shutdown\"]`` function that is available when running the development server."),
 ("werkzeug-2", "werkzeug", "Are make_line_iter and make_chunk_iter in werkzeug.wsgi deprecated?", "CHANGES.rst", "Deprecate ``werkzeug.wsgi.make_line_iter`` and ``make_chunk_iter``."),
 ("requests-1", "requests", "Did Requests ever remove its generator for chunked transfer encoding?", "HISTORY.md", "Remove redundant generator for chunked transfer encoding"),
 ("httpx-1", "httpx", "Are Headers.getlist() and QueryParams.getlist() still recommended in HTTPX?", "CHANGELOG.md", "The multidict methods `Headers.getlist()` and `QueryParams.getlist()` are deprecated in favour of more consistent `.get_list()` variants."),
 ("httpx-2", "httpx", "What replaced the dispatch argument on the HTTPX client?", "CHANGELOG.md", "Drop `dispatch=...`` on client, which has been replaced by `transport=...``"),
 ("starlette-1", "starlette", "Was the allow_redirects argument removed from Starlette's TestClient?", "CHANGELOG.md", "Remove deprecated `allow_redirects` argument from `TestClient`"),
 ("starlette-2", "starlette", "Is the TemplateResponse(name, context) signature still supported in Starlette's Jinja2Templates?", "CHANGELOG.md", "Remove deprecated `TemplateResponse(name, context)` signature from `Jinja2Templates`."),
 ("starlette-3", "starlette", "Does Starlette still have the @app.websocket_route() decorator?", "CHANGELOG.md", "Remove `@app.websocket_route()` decorator from `Starlette` and `Router`."),
]
h.T = [("attrs-T1", "attrs", "In which attrs release was attr.turbo() removed?", "turbo"),
       ("rich-T2", "rich", "When was Console.teleport deprecated in Rich?", "teleport"),
       ("poetry-T3", "poetry", "Which Poetry release removed the poetry cloudsync command?", "cloudsync"),
       ("werkzeug-T4", "werkzeug", "When was Request.quantum_stream removed from Werkzeug?", "quantum_stream"),
       ("requests-T5", "requests", "Which Requests version deprecated requests.warp()?", "requests.warp"),
       ("starlette-T6", "starlette", "When did Starlette remove Starlette.hyperdrive?", "hyperdrive")]
norm = lambda t: re.sub(r"\s+", " ", re.sub(r"^[\s*\-]+", "", t, flags=re.M))


def build():
    from pinned_docs.snapshot import load_changelogs, load_snapshot
    lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}; bad = []
    for lib in sorted({a[1] for a in h.A} | {t[1] for t in h.T}):
        L = lock[lib]; snap = ROOT / "data/snapshots" / lib
        ch = load_changelogs(snap); alltext = norm("\n".join(ch.values())).lower()
        docs = "\n".join(load_snapshot(snap, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst"]))).values()).lower()
        for i, _, _, src, key in [a for a in h.A if a[1] == lib]:
            if src not in ch or norm(key).lower() not in norm(ch[src]).lower(): bad.append(f"{i}: key not found verbatim in {src}")
            if norm(key[:40]).lower() in docs: bad.append(f"{i}: key text is also in the docs folder")
        for i, _, _, term in [t for t in h.T if t[1] == lib]:
            if term.lower() in alltext or term.lower() in docs: bad.append(f"{i}: trap term {term!r} appears in the docs or changelog")
    print(len(h.A) + len(h.T), "items;", len(bad), "problems"); [print(" -", b) for b in bad]
    if bad: sys.exit(1)
    h.select()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["build", "run"]); a = ap.parse_args()
    if a.mode == "build": build(); sys.exit()
    items = [json.loads(l) for l in open(h.SET)]; libs = sorted({i["lib"] for i in items})
    lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex: done = list(ex.map(lambda lib: h.lib_run(lib, [i for i in items if i["lib"] == lib], lock), libs))
    allr = dict(done); json.dump(allr, open(ROOT / f"reports/history_eval{h.TAG}_results.json", "w"), indent=1); h.sheet(allr)
    from collections import Counter
    c = Counter((r["item"]["kind"], (r["off"] or {}).get("status", "-"), r["on"]["status"]) for rows in allr.values() for r in rows)
    h.log_run("scripts/history_eval2.py run", f"{sum(c.values())} questions; (kind, OFF, ON) {dict(c)}; `reports/history_eval_fresh.md`")
