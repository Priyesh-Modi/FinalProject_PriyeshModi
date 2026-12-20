#!/usr/bin/env python3
"""Does retrieving per part of a multi-part question get both parts into the passages (and the answer)?
  build     : write data/eval/per_part_eval.jsonl and verify every key string occurs in that library's docs
  retrieval : no model: both keys in the union of the k=6 passages, whole-question search vs per-part search
  run       : real agent, coverage ON: the 16 questions with per_part OFF and ON; the 12 mixed coverage questions with per_part ON
  score     : apply data/per_part_adoption_rule.json"""
import argparse, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SET = ROOT / "data/eval/per_part_eval.jsonl"
Q = [  # (id, lib, question, key of part 1, key of part 2) -- both parts are in the docs
 ("P01", "flask", "How do I register a custom error handler for 404 errors, and how do I change the folder static files are served from?", "errorhandler", "static_folder"),
 ("P02", "pytest", "How do I skip a test conditionally, and how do I capture log output inside a test?", "skipif", "caplog"),
 ("P03", "numpy", "How do I reshape an array, and how do I compute a matrix product?", "reshape", "matmul"),
 ("P04", "typer", "How do I show a progress bar, and how do I prompt the user for a hidden password?", "progressbar", "hide_input"),
 ("P05", "pydantic", "How do I define a computed field on a model, and how do I turn on strict mode for a model?", "computed_field", "strict=True"),
 ("P06", "poetry", "How do I publish a package to PyPI, and how do I bump the package version?", "poetry publish", "poetry version"),
 ("P07", "sphinx", "How do I add a custom CSS file to the HTML output, and how do I cross-reference a Python function?", "html_css_files", ":func:"),
 ("P08", "rails", "How do I add a validation to a model, and how do I declare a has_many association?", "validates", "has_many"),
 ("P09", "click", "How do I add a confirmation prompt to an option, and how do I create a command group?", "confirmation_prompt", "click.group"),
 ("P10", "django", "How do I write a custom management command, and how do I use select_related to avoid extra queries?", "BaseCommand", "select_related"),
 ("P11", "requests", "How do I upload a file as multipart form data, and how do I stream a large download?", "files=", "stream=True"),
 ("P12", "jinja", "How do I write a custom filter, and how do I turn on automatic HTML escaping?", "filters", "autoescape"),
 ("P13", "httpx", "How do I set a default timeout on a client, and how do I make requests with an async client?", "Timeout", "AsyncClient"),
 ("P14", "celery", "How do I retry a failed task, and how do I schedule a periodic task?", "self.retry(", "beat_schedule"),
 ("P15", "fastapi", "How do I add CORS middleware, and how do I run background tasks after returning a response?", "CORSMiddleware", "BackgroundTasks"),
 ("P16", "scikit-learn", "How do I run cross-validation, and how do I scale features with StandardScaler?", "cross_val_score", "StandardScaler"),
]


def _lock(): return {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
def _pages(lib, L):
    from pinned_docs.snapshot import load_snapshot
    return load_snapshot(ROOT / "data/snapshots" / lib, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst", ".adoc", ".asciidoc"])))


def build():
    lock = _lock(); bad = []; rows = []; cache = {}
    for id_, lib, q, k1, k2 in Q:
        text = cache.setdefault(lib, "\n".join(_pages(lib, lock[lib]).values()).lower())
        bad += [f"{id_}: key {k!r} not in the {lib} docs" for k in (k1, k2) if k.lower() not in text]
        rows.append({"id": id_, "lib": lib, "question": q, "keys": [k1, k2]})
    print(len(rows), "questions;", len(bad), "problems"); [print(" -", b) for b in bad]
    if bad: sys.exit(1)
    SET.write_text("".join(json.dumps(r) + "\n" for r in rows)); print("->", SET)


def _agent(lib, per_part):
    from pinned_docs.agent import Agent
    from pinned_docs.models import ClaudeCLI
    L = _lock()[lib]
    return Agent(lib, L["tag"], _pages(lib, L), ClaudeCLI(), k=6, refusal_retry_k=20, coverage=True, per_part=per_part)


def retrieval():
    items = [json.loads(l) for l in open(SET)]; res = {"n": len(items), "baseline_both": 0, "per_part_both": 0, "baseline_any": 0, "per_part_any": 0}
    for it in items:
        L = _lock()[it["lib"]]
        from pinned_docs.agent import Agent
        ag = {pp: Agent(it["lib"], L["tag"], _pages(it["lib"], L), None, k=6, per_part=pp) for pp in (False, True)}
        for pp, name in ((False, "baseline"), (True, "per_part")):
            txt = " ".join(c.text for _, c in ag[pp]._search(it["question"], 6)).lower()
            found = [k.lower() in txt for k in it["keys"]]
            res[f"{name}_both"] += all(found); res[f"{name}_any"] += any(found)
    json.dump(res, open(ROOT / "reports/per_part_retrieval.json", "w"), indent=1); print(json.dumps(res, indent=1))


def run():
    from pinned_docs.runlog import log_run
    items = [json.loads(l) for l in open(SET)]
    mixed = [json.loads(l) for l in open(ROOT / "data/eval/coverage_eval.jsonl")]; mixed = [m for m in mixed if m["kind"] == "mixed"]
    jobs = [(i, "pair", False) for i in items] + [(i, "pair", True) for i in items] + [(m, "mixed", True) for m in mixed]
    def go(j):
        it, kind, pp = j; r = _agent(it["lib"], pp).ask(it["question"]); print(it["id"], kind, "pp" if pp else "base", r["status"], flush=True)
        return {"item": it, "kind": kind, "per_part": pp, "result": r}
    with ThreadPoolExecutor(4) as ex: out = list(ex.map(go, jobs))
    json.dump(out, open(ROOT / "reports/per_part_results.json", "w"), indent=1)
    log_run("scripts/per_part_eval.py run", f"{len(out)} agent runs (coverage ON): 16 two-part questions with per_part OFF and ON, 12 mixed with per_part ON; raw `reports/per_part_results.json`")


def _text(r):
    a = r.get("answer") or {}
    return ((a.get("code") or "") + " " + " ".join(c.get("text", "") + " " + c.get("quote", "") for c in a.get("claims", []))).lower()


def score():
    out = json.load(open(ROOT / "reports/per_part_results.json")); ret = json.load(open(ROOT / "reports/per_part_retrieval.json"))
    def both(o): return o["result"]["status"] == "QUOTES_FOUND" and all(k.lower() in _text(o["result"]) for k in o["item"]["keys"])
    pair = [o for o in out if o["kind"] == "pair"]; mixed = [o for o in out if o["kind"] == "mixed"]
    res = {"a_retrieval_both_baseline": ret["baseline_both"], "a_retrieval_both_per_part": ret["per_part_both"],
           "b_answers_both_baseline": sum(both(o) for o in pair if not o["per_part"]), "b_answers_both_per_part": sum(both(o) for o in pair if o["per_part"]),
           "c_mixed_named": sum(o["result"]["status"] == "QUOTES_FOUND" and any(b.lower() in " ".join(o["result"].get("not_covered") or []).lower() or (("_" in b) and b.split("_")[0].lower() in " ".join(o["result"].get("not_covered") or []).lower()) for b in o["item"]["b_terms"]) for o in mixed),
           "c_mixed_A_answered": sum(o["result"]["status"] == "QUOTES_FOUND" and any(t.lower() in _text(o["result"]) for t in o["item"]["a_terms"]) for o in mixed),
           "nonempty_not_covered_baseline": sum(bool(o["result"].get("not_covered")) for o in pair if not o["per_part"]),
           "nonempty_not_covered_per_part": sum(bool(o["result"].get("not_covered")) for o in pair if o["per_part"])}
    res["a_pass"] = res["a_retrieval_both_per_part"] >= res["a_retrieval_both_baseline"] + 3
    res["b_pass"] = res["b_answers_both_per_part"] >= res["b_answers_both_baseline"] + 3
    res["c_pass"] = res["c_mixed_named"] >= 9 and res["c_mixed_A_answered"] >= 9
    res["adopted"] = res["a_pass"] and res["b_pass"] and res["c_pass"]
    json.dump(res, open(ROOT / "reports/per_part_scores.json", "w"), indent=1); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["build", "retrieval", "run", "score"]); a = ap.parse_args()
    {"build": build, "retrieval": retrieval, "run": run, "score": score}[a.mode]()
