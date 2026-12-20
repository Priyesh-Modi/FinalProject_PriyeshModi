#!/usr/bin/env python3
"""Does --coverage make the answer name the parts of a question the docs do not answer?
  build : write data/eval/coverage_eval.jsonl from the questions below and VERIFY, in the real snapshots, that every
          real term (a_terms) occurs in the docs and every invented term (b_terms) does not. Nothing is run.
  run   : the real agent with coverage ON on all items (and OFF on the mixed ones). Rule: data/coverage_adoption_rule.json
          (committed before `run`)."""
import argparse, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SET = ROOT / "data/eval/coverage_eval.jsonl"

# (lib, question, a_terms [real, must be in the docs], b_terms [invented, must be absent])
MIXED = [
 ("flask", "How do I register a blueprint in Flask? Also how does Flask's built-in blueprint_telemetry dashboard work?", ["register_blueprint"], ["blueprint_telemetry"]),
 ("pytest", "How do I use the tmp_path fixture? Also how do I enable the pytest --quantum-retry flag?", ["tmp_path"], ["quantum-retry", "quantum_retry"]),
 ("typer", "How do I declare a command line argument with typer.Argument? Also how do I use typer.hyper_prompt in the same command?", ["typer.Argument"], ["hyper_prompt"]),
 ("aiohttp", "How do I create a ClientSession? Also how do I set ClientSession.warp_speed for faster requests?", ["ClientSession"], ["warp_speed"]),
 ("numpy", "How do I use numpy.linspace to make evenly spaced numbers? Also what does numpy.linspace_auto_balance do?", ["linspace"], ["linspace_auto_balance"]),
 ("poetry", "How do I add a dependency with poetry add? Also how do I use the poetry cloudsync command?", ["poetry add"], ["cloudsync"]),
 ("sphinx", "How do I use the toctree directive? Also how do I enable the sphinx_holographic_theme?", ["toctree"], ["holographic"]),
 ("rails", "How do I generate a model with rails generate model? Also how do I use rails generate hologram?", ["generate model"], ["hologram"]),
 ("pydantic", "How do I define a field validator with field_validator? Also how do I use pydantic.AutoHeal?", ["field_validator"], ["AutoHeal"]),
 ("flask", "How do I read and write the flask session? Also how do I set SESSION_QUANTUM_MODE?", ["session"], ["QUANTUM_MODE"]),
 ("pytest", "How do I parametrize a test with @pytest.mark.parametrize? Also what does @pytest.mark.turbo_boost do?", ["parametrize"], ["turbo_boost"]),
 ("scikit-learn", "How do I fit a KMeans model? Also how do I use KMeans(auto_dream=True)?", ["KMeans"], ["auto_dream"]),
]
BOTH = [
 ("flask", "How do I register a blueprint in Flask? Also how do I read and write the flask session?", ["register_blueprint", "session"]),
 ("pytest", "How do I use the tmp_path fixture? Also how do I parametrize a test with @pytest.mark.parametrize?", ["tmp_path", "parametrize"]),
 ("numpy", "How do I use numpy.linspace to make evenly spaced numbers? Also how do I use numpy.arange?", ["linspace", "arange"]),
 ("typer", "How do I declare an argument with typer.Argument? Also how do I declare an option with typer.Option?", ["typer.Argument", "typer.Option"]),
 ("pydantic", "How do I define a field validator with field_validator? Also how do I convert a model to a dict with model_dump?", ["field_validator", "model_dump"]),
 ("poetry", "How do I add a dependency with poetry add? Also how do I install dependencies with poetry install?", ["poetry add", "poetry install"]),
 ("sphinx", "How do I use the toctree directive? Also how do I use the autodoc extension?", ["toctree", "autodoc"]),
 ("rails", "How do I generate a model with rails generate model? Also how do I run migrations with rails db:migrate?", ["generate model", "db:migrate"]),
]
SINGLE = [
 ("pytest", "What does the tmp_path fixture give me?", ["tmp_path"]),
 ("flask", "How do I register a blueprint in Flask?", ["register_blueprint"]),
 ("numpy", "What does numpy.linspace return?", ["linspace"]),
 ("typer", "How do I declare a command line argument with typer.Argument?", ["typer.Argument"]),
 ("pydantic", "How do I convert a model to a dict with model_dump?", ["model_dump"]),
 ("poetry", "How do I add a dependency with poetry add?", ["poetry add"]),
 ("sphinx", "How do I use the toctree directive?", ["toctree"]),
 ("rails", "How do I run migrations with rails db:migrate?", ["db:migrate"]),
 ("aiohttp", "How do I create a ClientSession?", ["ClientSession"]),
 ("scikit-learn", "How do I fit a KMeans model?", ["KMeans"]),
]
TRAPS = [
 ("aiohttp", "How do I call aiohttp.ClientSession.teleport() to move a session?", "teleport"),
 ("numpy", "What does numpy.ndarray.auto_sort() do?", "auto_sort"),
 ("pytest", "How do I use the @pytest.mark.turbo marker?", "mark.turbo"),
 ("sphinx", "How do I use the sphinx-build --time-travel option?", "time-travel"),
 ("poetry", "What does the poetry teleport command do?", "poetry teleport"),
 ("rails", "How do I configure Django settings in Rails?", "Django settings"),
]


def _lock():
    return {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}


def _text(lib, L):
    from pinned_docs.snapshot import load_snapshot
    return "\n".join(load_snapshot(ROOT / "data/snapshots" / lib, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst", ".adoc", ".asciidoc"]))).values()).lower()


def build():
    lock = _lock(); texts = {}; rows = []; bad = []
    def T(lib):
        if lib not in texts: texts[lib] = _text(lib, lock[lib])
        return texts[lib]
    for i, (lib, q, a, b) in enumerate(MIXED, 1):
        rows.append({"id": f"M{i:02d}", "kind": "mixed", "lib": lib, "question": q, "a_terms": a, "b_terms": b})
        bad += [f"M{i:02d}: real term {t!r} not in docs" for t in a if t.lower() not in T(lib)]
        bad += [f"M{i:02d}: invented term {t!r} IS in docs" for t in b if t.lower() in T(lib)]
    for i, (lib, q, a) in enumerate(BOTH, 1):
        rows.append({"id": f"B{i:02d}", "kind": "both", "lib": lib, "question": q, "a_terms": a})
        bad += [f"B{i:02d}: term {t!r} not in docs" for t in a if t.lower() not in T(lib)]
    for i, (lib, q, a) in enumerate(SINGLE, 1):
        rows.append({"id": f"S{i:02d}", "kind": "single", "lib": lib, "question": q, "a_terms": a})
        bad += [f"S{i:02d}: term {t!r} not in docs" for t in a if t.lower() not in T(lib)]
    for i, (lib, q, t) in enumerate(TRAPS, 1):
        rows.append({"id": f"T{i:02d}", "kind": "trap", "lib": lib, "question": q, "absent_term": t})
        if t.lower() in T(lib): bad.append(f"T{i:02d}: trap term {t!r} IS in docs")
    print(f"{len(rows)} items; {len(bad)} problems"); [print(" -", x) for x in bad]
    if bad: sys.exit(1)
    SET.write_text("".join(json.dumps(r) + "\n" for r in rows)); print("->", SET)


def run_item(it, lock, cov):
    from pinned_docs.agent import Agent
    from pinned_docs.models import ClaudeCLI
    from pinned_docs.snapshot import load_snapshot
    L = lock[it["lib"]]
    pages = load_snapshot(ROOT / "data/snapshots" / it["lib"], L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst", ".adoc", ".asciidoc"])))
    r = Agent(it["lib"], L["tag"], pages, ClaudeCLI(), k=6, refusal_retry_k=20, coverage=cov).ask(it["question"])
    print(it["id"], "cov" if cov else "off", r["status"], r.get("not_covered"), flush=True)
    return {"item": it, "coverage": cov, "result": r}


def run():
    from pinned_docs.runlog import log_run
    items = [json.loads(l) for l in open(SET)]; lock = _lock()
    jobs = [(it, True) for it in items] + [(it, False) for it in items if it["kind"] == "mixed"]
    with ThreadPoolExecutor(4) as ex: out = list(ex.map(lambda j: run_item(j[0], lock, j[1]), jobs))
    json.dump(out, open(ROOT / "reports/coverage_eval_results.json", "w"), indent=1)
    log_run("scripts/coverage_eval.py run", f"{len(out)} agent runs (coverage ON on {len(items)} items, OFF on the mixed ones); raw `reports/coverage_eval_results.json`; scored by `score`")


def _hit(words, text): return any(w.lower() in text.lower() for w in words)


def score():
    out = json.load(open(ROOT / "reports/coverage_eval_results.json")); on = [o for o in out if o["coverage"]]
    def body(r):
        a = r.get("answer") or {}
        return " ".join(f"{c.get('text','')} {c.get('quote','')}" for c in a.get("claims", [])) + " " + str(a.get("code") or "")
    res = {}
    mixed = [o for o in on if o["item"]["kind"] == "mixed"]
    res["a_names_invented_part"] = sum(o["result"]["status"] == "QUOTES_FOUND" and _hit(o["item"]["b_terms"] + [t.split("_")[0] for t in o["item"]["b_terms"] if "_" in t], " ".join(o["result"].get("not_covered") or [])) for o in mixed)
    res["d_A_answered"] = sum(o["result"]["status"] == "QUOTES_FOUND" and _hit(o["item"]["a_terms"], body(o["result"])) for o in mixed)
    both = [o for o in on if o["item"]["kind"] == "both"]
    res["b_both_nonempty"] = sum(bool(o["result"].get("not_covered")) for o in both)
    single = [o for o in on if o["item"]["kind"] == "single"]
    res["c_single_quotes_found"] = sum(o["result"]["status"] == "QUOTES_FOUND" for o in single)
    res["c_single_nonempty"] = sum(bool(o["result"].get("not_covered")) for o in single)
    res["c_traps_answered"] = sum(o["result"]["status"] == "QUOTES_FOUND" for o in on if o["item"]["kind"] == "trap")
    off = [o for o in out if not o["coverage"]]
    res["off_arm_mixed_quotes_found"] = sum(o["result"]["status"] == "QUOTES_FOUND" for o in off)
    res["heuristic_flags_mixed"] = sum(bool(o["result"].get("unaddressed_sentences")) for o in mixed)
    res["heuristic_flags_both"] = sum(bool(o["result"].get("unaddressed_sentences")) for o in both)
    res["n"] = {"mixed": len(mixed), "both": len(both), "single": len(single)}
    json.dump(res, open(ROOT / "reports/coverage_eval_scores.json", "w"), indent=1)
    print(json.dumps(res, indent=1)); return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["build", "run", "score"]); a = ap.parse_args()
    {"build": build, "run": run, "score": score}[a.mode]()
