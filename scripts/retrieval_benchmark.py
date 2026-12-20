#!/usr/bin/env python3
"""Retrieval benchmark across libraries (no model call). For each model-written question (data/eval/auto/<lib>.jsonl),
is the chunk holding the key sentence ranked in the top K? Reports hit@6/10/20/50, MRR, build and query time, per library,
and macro-averages for the declared tuning and held-out library sets (data/benchmark_split.json).

What it measures: "does retrieval surface the passage the question was written from". Questions are model-written, so
vocabulary overlap can flatter it; results are also split by overlap (low = less lexical help).

usage: retrieval_benchmark.py --variant baseline|headings|headings_prior|... [--only a,b]
"""
import argparse, json, statistics, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.quotes import normalize
from pinned_docs.retrieval import BM25, chunk_pages
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_snapshot

VARIANTS = {   # name -> (chunk_pages kwargs, BM25 kwargs)
    "baseline": ({}, {}),
    "headings": ({"by_heading": True}, {"heading_weight": 2}),
    "headings_prior": ({"by_heading": True}, {"heading_weight": 2, "page_prior": 0.6}),
    "prior_only": ({}, {"page_prior": 0.6}),
    "heading_chunks_only": ({"by_heading": True}, {}),
    "stem": ({}, {"stemming": True}),
    "prefix3": ({}, {"prefix_min": 3}),
    "prefix4": ({}, {"prefix_min": 4}),
    "headings_stem": ({"by_heading": True}, {"heading_weight": 2, "stemming": True}),
    "headings_prior_stem": ({"by_heading": True}, {"heading_weight": 2, "page_prior": 0.6, "stemming": True}),
}
# --perturb: only questions containing a long word that people usually type short (or the reverse) are kept and rewritten that way
ABBREV = {"authentication": "auth", "configuration": "config", "environment": "env", "directory": "dir", "parameter": "param", "parameters": "params",
          "repository": "repo", "asynchronous": "async", "synchronous": "sync", "initialize": "init", "application": "app", "dependencies": "deps",
          "documentation": "docs", "temporary": "temp", "administrator": "admin", "information": "info", "development": "dev", "production": "prod"}
import re as _re
def perturb(q):
    for flip in (False, True):
        m = {v: k for k, v in ABBREV.items()} if flip else ABBREV
        pat = _re.compile(r"\b(" + "|".join(map(_re.escape, m)) + r")\b", _re.I)
        if pat.search(q): return pat.sub(lambda x: m[x.group(1).lower()], q), ("expand" if flip else "abbreviate")
    return None, None
KS = (6, 10, 20, 50)
LOW_OVERLAP = 0.35


def run_lib(lib, variant, do_perturb=False):
    ck, bk = VARIANTS[variant]
    qs = [json.loads(l) for l in open(ROOT / f"data/eval/auto/{lib['name']}.jsonl") if l.strip()]
    pages = load_snapshot(ROOT / "data/snapshots" / lib["name"], lib["docs"], tuple(lib.get("suffixes", [".md", ".mdx", ".rst"])))
    t0 = time.time(); chunks = chunk_pages(pages, **ck); idx = BM25(chunks, **bk); build = time.time() - t0
    if do_perturb:
        new = []
        for q in qs:
            pq, how = perturb(q["question"])
            if pq: new.append({**q, "question": pq, "perturb": how})
        qs = new
    norm = {}
    rows, unresolved = [], 0
    qt = 0.0
    for q in qs:
        g = normalize(q["gold_quote"])
        in_src = [c for c in chunks if c.source == q["gold_source"]]
        full = {(c.source, c.index) for c in in_src if g in norm.setdefault((c.source, c.index), normalize(c.text))}
        # a variant that splits sentences differently must not change which questions count: if no chunk holds the whole
        # key sentence, a chunk holding either half of it is accepted; if still none, the question is a MISS, never dropped
        h = len(g) // 2
        gold = full or {(c.source, c.index) for c in in_src if g[:h] in norm.setdefault((c.source, c.index), normalize(c.text)) or g[h:] in norm[(c.source, c.index)]}
        if not full: unresolved += 1
        if not gold:
            rows.append({"id": q["id"], "rank": None, "overlap": q["overlap"], "unresolved": True}); continue
        t1 = time.time(); ranked = [(c.source, c.index) for _, c in idx.search(q["question"], max(KS))]; qt += time.time() - t1
        rank = next((i + 1 for i, k in enumerate(ranked) if k in gold), None)
        rows.append({"id": q["id"], "rank": rank, "overlap": q["overlap"]})
    return {"lib": lib["name"], "questions": len(qs), "scored": len(rows), "key_not_whole_in_one_chunk": unresolved, "chunks": len(chunks),
            "pages": len(pages), "build_s": round(build, 2), "ms_per_query": round(1000 * qt / max(1, len(rows)), 1),
            **{f"hit@{k}": round(sum(r["rank"] is not None and r["rank"] <= k for r in rows) / max(1, len(rows)), 3) for k in KS},
            "mrr": round(sum(1 / r["rank"] for r in rows if r["rank"]) / max(1, len(rows)), 3),
            "rows": rows}


def avg(rs, key): return round(statistics.mean(r[key] for r in rs), 3) if rs else None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--variant", default="baseline", choices=list(VARIANTS)); ap.add_argument("--only"); ap.add_argument("--tag", default="", help="suffix for the report file names (so a partial run never overwrites a full one)"); ap.add_argument("--perturb", action="store_true", help="evaluate only questions containing a long word people usually type short (or the reverse), rewritten that way"); ap.add_argument("--tuning-only", action="store_true", help="skip the held-out libraries (use while choosing a variant)")
    a = ap.parse_args()
    split = json.load(open(ROOT / "data/benchmark_split.json"))
    lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
    names = [n for n in split["tuning"] + split["held_out"] if (ROOT / f"data/eval/auto/{n}.jsonl").exists() and (ROOT / f"data/eval/auto/{n}.jsonl").stat().st_size]
    if a.tuning_only: names = [n for n in names if n in split["tuning"]]
    if a.only: names = [n for n in names if n in a.only.split(",")]
    res = []
    for n in names:
        r = run_lib(lock[n], a.variant, a.perturb); r["set"] = "held_out" if n in split["held_out"] else "tuning"; res.append(r)
        print(f"{n:18} {r['set']:9} n={r['scored']:2} hit@6={r['hit@6']:.2f} hit@20={r['hit@20']:.2f} mrr={r['mrr']:.2f}  {r['chunks']:5} chunks  build {r['build_s']}s  {r['ms_per_query']}ms/q", flush=True)
    summ = {}
    for label, sel in (("all", res), ("tuning", [r for r in res if r["set"] == "tuning"]), ("held_out", [r for r in res if r["set"] == "held_out"])):
        allrows = [x for r in sel for x in r["rows"]]
        summ[label] = {"libraries": len(sel), "questions": len(allrows),
                       **{f"macro_hit@{k}": avg(sel, f"hit@{k}") for k in KS}, "macro_mrr": avg(sel, "mrr"),
                       "micro_hit@6": round(sum(x["rank"] is not None and x["rank"] <= 6 for x in allrows) / max(1, len(allrows)), 3),
                       "low_overlap_hit@6": round(sum(x["rank"] is not None and x["rank"] <= 6 for x in allrows if x["overlap"] < LOW_OVERLAP) / max(1, sum(x["overlap"] < LOW_OVERLAP for x in allrows)), 3),
                       "low_overlap_n": sum(x["overlap"] < LOW_OVERLAP for x in allrows),
                       "worst_libs_hit@6": sorted([(r["hit@6"], r["lib"]) for r in sel])[:5]}
    out = ROOT / f"reports/retrieval_benchmark_{a.variant}{'_perturbed' if a.perturb else ''}{'_tuning_only' if a.tuning_only else ''}{a.tag}"
    json.dump({"variant": a.variant, "summary": summ, "libraries": [{k: v for k, v in r.items() if k != "rows"} for r in res]}, open(str(out) + ".json", "w"), indent=1)
    md = [f"# Retrieval benchmark: variant `{a.variant}`\n", "| Library | Set | Scored | hit@6 | hit@10 | hit@20 | MRR | Chunks | Build s | ms/query |", "|---|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['lib']} | {r['set']} | {r['scored']} | {r['hit@6']:.2f} | {r['hit@10']:.2f} | {r['hit@20']:.2f} | {r['mrr']:.2f} | {r['chunks']} | {r['build_s']} | {r['ms_per_query']} |" for r in res]
    md.append("\n| Group | Libraries | Questions | macro hit@6 | macro hit@10 | macro hit@20 | micro hit@6 | hit@6 on low-overlap questions |\n|---|---|---|---|---|---|---|---|")
    md += [f"| {k} | {v['libraries']} | {v['questions']} | {v['macro_hit@6']} | {v['macro_hit@10']} | {v['macro_hit@20']} | {v['micro_hit@6']} | {v['low_overlap_hit@6']} (n={v['low_overlap_n']}) |" for k, v in summ.items()]
    Path(str(out) + ".md").write_text("\n".join(md) + "\n")
    print(json.dumps(summ, indent=1))
    log_run("scripts/retrieval_benchmark.py " + " ".join(sys.argv[1:]), f"{len(res)} libraries; macro hit@6 all={summ['all']['macro_hit@6']} tuning={summ['tuning']['macro_hit@6']} held_out={summ['held_out']['macro_hit@6']}; `{out.relative_to(ROOT)}.md`")
