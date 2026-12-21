#!/usr/bin/env python3
"""Does searching the example files that FastAPI's docs include from outside the docs folder (docs_src/) help code questions?
  build     : write data/eval/examples_eval.jsonl; verify every key string is in its example file and every trap term is in neither the docs nor the examples.
  retrieval : no model. For the TUNING half: is a file containing the key in the top 3 example passages, indexed plain vs with the including page's context?
  run       : real agent on the TEST half (examples ON and OFF) and the traps (ON). Rule: data/examples_adoption_rule.json (committed before `retrieval` and `run`).
  score     : apply the rule's automatic scoring."""
import argparse, hashlib, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SET = ROOT / "data/eval/examples_eval.jsonl"
# (id, gold example file, question, key string that must occur in the file and in a correct answer's code or quotes)
Q = [
 ("E01", "schema_extra_example/tutorial005.py", "Show me how to give a request body several named examples that appear in the interactive docs.", "openapi_examples"),
 ("E02", "schema_extra_example/tutorial003.py", "How do I add an example payload to a request body in FastAPI? Show code.", "examples=["),
 ("E03", "header_param_models/tutorial002.py", "How can I reject extra headers that are not declared in my Pydantic header model?", '"extra": "forbid"'),
 ("E04", "dependencies/tutorial003.py", "Show an example of using a class instead of a function as a dependency.", "Depends(CommonQueryParams)"),
 ("E05", "response_model/tutorial001.py", "Show how to declare that an endpoint returns a list of Item models using the response_model parameter.", "response_model=list[Item]"),
 ("E06", "body_multiple_params/tutorial001.py", "How do I combine a path parameter, an optional query parameter and an optional body in one endpoint?", "item: Item | None = None"),
 ("E07", "dependencies/tutorial008d.py", "Show an example of what happens when I raise an error from a dependency that uses yield.", "except InternalError"),
 ("E08", "body_multiple_params/tutorial005.py", "How do I make a single body model be expected under a key with the model's name instead of as the plain body?", "Body(embed=True)"),
 ("E09", "request_files/tutorial001_03.py", "How do I add a description to a file upload parameter?", "File(description="),
 ("E10", "extending_openapi/tutorial001.py", "How do I customize the generated OpenAPI schema's title and version with my own function?", "get_openapi("),
 ("E11", "request_form_models/tutorial007.py", "Show how to accept different form models depending on the value of a field.", 'Literal["person"]'),
 ("E12", "path_operation_configuration/tutorial003.py", "How do I set a summary and a description on a path operation decorator?", 'summary="Create an item"'),
 ("E13", "response_model/tutorial006.py", "Show how to return only some of a model's fields from an endpoint.", "response_model_include"),
 ("E14", "dependencies/tutorial006.py", "Show how to add dependencies to a path operation decorator when I do not need their return value.", "dependencies=[Depends("),
 ("E15", "dependencies/tutorial001_02.py", "How can I avoid repeating a dependency's Annotated declaration across several endpoints?", "CommonsDep = Annotated[dict, Depends(common_parameters)]"),
 ("E16", "security/tutorial003.py", "How do I protect an endpoint with a bearer token and get the current user? Show code.", 'OAuth2PasswordBearer(tokenUrl="token")'),
 ("E17", "additional_status_codes/tutorial001.py", "How do I return a 201 from a PUT only when an item is created and 200 otherwise?", "status.HTTP_201_CREATED"),
 ("E18", "additional_responses/tutorial001.py", "Show how to document a 404 response model for an endpoint.", 'responses={404: {"model": Message}}'),
 ("E19", "body_nested_models/tutorial001.py", "How do I declare a list field inside a Pydantic body model?", "tags: list = []"),
 ("E20", "request_form_models/tutorial005.py", "How can I receive a form field and a Pydantic model together in one form?", "Annotated[Profile | None, Form()]"),
 ("E21", "response_model/tutorial001_01.py", "How do I use the return type annotation to filter and validate the response?", "-> list[Item]"),
 ("E22", "dependencies/tutorial004.py", "Is there a shortcut for a class dependency that avoids repeating the class name?", "Depends()]"),
 ("E23", "body_nested_models/tutorial004.py", "How do I nest one Pydantic model inside another in the request body?", "image: Image | None = None"),
 ("E24", "request_files/tutorial001_02.py", "How do I make a file upload optional?", "file: UploadFile | None = None"),
]
TRAPS = [
 ("X01", "Show me an example of FastAPI's @app.rate_limit() decorator.", "rate_limit"),
 ("X02", "Show me code that calls fastapi.warp_drive() to speed up a request.", "warp_drive"),
 ("X03", "Write an example using FastAPI's built-in AutoCache middleware.", "AutoCache"),
 ("X04", "Show me an example of Depends(auto_retry=True).", "auto_retry"),
 ("X05", "How do I use @app.resolver to define a GraphQL field? Show code.", "app.resolver"),
 ("X06", "Write code using FastAPI's quantum_mode setting.", "quantum_mode"),
]
LIB = "fastapi"


def half(id_): return "tune" if int(hashlib.sha256(id_.encode()).hexdigest(), 16) % 2 == 0 else "test"


def _load():
    from pinned_docs.snapshot import include_context, load_examples, load_snapshot
    L = next(l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"] if l["name"] == LIB)
    pages = load_snapshot(ROOT / "data/snapshots" / LIB, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst"])))
    ex = load_examples(ROOT / "data/snapshots" / LIB, L["examples"])
    return L, pages, ex, include_context(pages, ex)


def build():
    L, pages, ex, ctx = _load(); rows, bad = [], []
    alltext = "\n".join(pages.values()) + "\n".join(ex.values())
    for id_, f, q, key in Q:
        path = "docs_src/" + f
        if path not in ex: bad.append(f"{id_}: {path} not among the loaded example files")
        elif key not in ex[path]: bad.append(f"{id_}: key {key!r} not in {path}")
        rows.append({"id": id_, "kind": "question", "half": half(id_), "gold_file": path, "question": q, "key": key})
    for id_, q, t in TRAPS:
        if t.lower() in alltext.lower(): bad.append(f"{id_}: trap term {t!r} IS in the docs or examples")
        rows.append({"id": id_, "kind": "trap", "question": q, "absent_term": t})
    print(len(rows), "items;", sum(r.get("half") == "tune" for r in rows), "tune,", sum(r.get("half") == "test" for r in rows), "test;", len(bad), "problems")
    for b in bad: print(" -", b)
    if bad: sys.exit(1)
    SET.write_text("".join(json.dumps(r) + "\n" for r in rows)); print("->", SET)


def retrieval():
    from pinned_docs.retrieval import BM25, chunk_pages
    L, pages, ex, ctx = _load(); chunks = chunk_pages(ex)
    idx = {"plain": BM25(chunks), "context": BM25(chunks, source_extra=ctx)}
    items = [json.loads(l) for l in open(SET)]; res = {}
    for name, ix in idx.items():
        for h in ("tune", "test"):
            qs = [i for i in items if i["kind"] == "question" and i["half"] == h]
            hit = sum(any(i["key"] in c.text for _, c in ix.search(i["question"], 3)) for i in qs)
            res[f"{name}_{h}_hit@3"] = hit; res[f"{h}_n"] = len(qs)
    json.dump(res, open(ROOT / "reports/examples_retrieval.json", "w"), indent=1); print(json.dumps(res, indent=1))


def _agent(use):
    from pinned_docs.agent import Agent
    from pinned_docs.models import ClaudeCLI
    L, pages, ex, ctx = _load()
    kw = {"example_pages": ex, "example_context": ctx if use == "context" else None} if use else {}
    return Agent(LIB, L["tag"], pages, ClaudeCLI(), k=6, refusal_retry_k=20, **kw)


def run():
    from pinned_docs.runlog import log_run
    chosen = json.load(open(ROOT / "reports/examples_retrieval.json")).get("chosen_variant") or "plain"
    items = [json.loads(l) for l in open(SET)]
    jobs = [(i, chosen) for i in items if i["kind"] == "trap" or i["half"] == "test"] + [(i, None) for i in items if i["kind"] == "question" and i["half"] == "test"]
    agents = {chosen: _agent(chosen), None: _agent(None)}
    def go(j):
        i, use = j; r = agents[use].ask(i["question"]); print(i["id"], use or "OFF", r["status"], flush=True); return {"item": i, "variant": use, "result": r}
    with ThreadPoolExecutor(4) as ex_: out = list(ex_.map(go, jobs))
    json.dump(out, open(ROOT / "reports/examples_eval_results.json", "w"), indent=1)
    log_run("scripts/examples_eval.py run", f"{len(out)} agent runs on fastapi (variant {chosen!r} ON for the 12 test questions and 6 traps, OFF for the 12 test questions); raw `reports/examples_eval_results.json`")


def _has(r, key):
    a = r.get("answer") or {}
    t = (a.get("code") or "") + " ".join(c.get("quote", "") for c in a.get("claims", []))
    return r["status"] == "QUOTES_FOUND" and key in t


def score():
    out = json.load(open(ROOT / "reports/examples_eval_results.json")); ret = json.load(open(ROOT / "reports/examples_retrieval.json"))
    on = [o for o in out if o["variant"] and o["item"]["kind"] == "question"]; off = [o for o in out if not o["variant"]]
    traps = [o for o in out if o["item"]["kind"] == "trap"]
    res = {"chosen_variant": ret.get("chosen_variant"), "a_test_hit@3": ret.get(f"{ret.get('chosen_variant')}_test_hit@3"),
           "b_on_answers_with_key": sum(_has(o["result"], o["item"]["key"]) for o in on), "b_off_answers_with_key": sum(_has(o["result"], o["item"]["key"]) for o in off),
           "c_traps_answered": sum(o["result"]["status"] == "QUOTES_FOUND" for o in traps),
           "d_on_rejected": sum(o["result"]["status"] == "REJECTED" for o in on), "d_off_rejected": sum(o["result"]["status"] == "REJECTED" for o in off),
           "n_test": len(on)}
    res["a_pass"] = (res["a_test_hit@3"] or 0) >= 8
    res["b_pass"] = res["b_on_answers_with_key"] >= res["b_off_answers_with_key"] + 3
    res["c_pass"] = res["c_traps_answered"] == 0
    res["d_pass"] = res["d_on_rejected"] <= res["d_off_rejected"] + 1
    res["adopted"] = all(res[k] for k in ("a_pass", "b_pass", "c_pass", "d_pass"))
    json.dump(res, open(ROOT / "reports/examples_scores.json", "w"), indent=1); print(json.dumps(res, indent=1))


def choose():
    r = json.load(open(ROOT / "reports/examples_retrieval.json"))
    r["chosen_variant"] = "context" if r["context_tune_hit@3"] > r["plain_tune_hit@3"] else "plain"   # a tie goes to plain (simpler)
    json.dump(r, open(ROOT / "reports/examples_retrieval.json", "w"), indent=1); print("chosen:", r["chosen_variant"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["build", "retrieval", "choose", "run", "score"]); a = ap.parse_args()
    {"build": build, "retrieval": retrieval, "choose": choose, "run": run, "score": score}[a.mode]()
