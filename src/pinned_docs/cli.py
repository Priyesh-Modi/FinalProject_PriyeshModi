from __future__ import annotations

import argparse
import json
import sys

from .quotes import check_answer
from .snapshot import SnapshotError, load_snapshot, manifest


def _versions(a) -> int:
    import pathlib
    from .versions import version_check
    root = pathlib.Path(__file__).resolve().parents[2]
    lock = json.load(open(root / "data/libraries.lock.json"))["libraries"]
    print(f"{'library':24} {'pinned docs':14} {'your project':28} verdict")
    for lib in lock:
        vc = version_check(lib, a.project); f = vc["found"]
        print(f"{lib['name']:24} {lib['tag']:14} {(f['version'] + ' (' + f['kind'] + ', ' + f['source'] + ')') if f else '-':28} {vc['verdict']}")
    print("\nOnly libraries your project actually lists are meaningful; NOT_LISTED means it was not found in its dependency files.")
    return 0


def _print_onboard(r) -> None:
    m = r["manifest"]
    print(f"{'reusing' if r.get('reused') else 'registered'} {r['name']} at {r['tag']} (" + ("pinned to a COMMIT, not a release" if r.get("pinned_to") == "commit" else f"tag chosen: {r['tag_how']}") + ")")
    print(f"  docs folder : {r['docs']}  ({r['files'] if r.get('files') is not None else 'n/a'} files; file types {r['suffixes']})")
    if r.get("candidates"): print(f"  considered  : {r['candidates']}" + (f"; descended via {r['descended']}" if r["descended"] else ""))
    print(f"  snapshot    : {m['pages']} pages, {m['words']} words, sha256 {m['content_sha256'][:12]}...")
    if r.get("link"): print(f"  link        : {r['link']['via']}: " + "; ".join(r["link"]["notes"]))
    if r.get("note"): print(f"  version     : {r['note']}")
    for note in r.get("content_notes") or []: print(f"  NOTE: {note}")
    ad = r.get("autodoc")
    if ad and ad["share"] >= 0.10:
        print(f"  NOTE: {ad['pages_with_autodoc']} of {ad['pages']} pages ({ad['share']:.0%}) use autodoc directives: their descriptions are pulled from source-code docstrings at build time and are NOT in the text this tool reads, so API-reference questions may be refused.")
    print("  (the docs folder and tag above were chosen by heuristics; check them if the answer looks off)")


def _add(a) -> int:
    import pathlib
    from .onboard import OnboardError, onboard
    root = pathlib.Path(__file__).resolve().parents[2]
    try:
        r = onboard(a.repo, root, name=a.name, tag=a.tag, docs=a.docs, suffixes=a.suffixes.split(",") if a.suffixes else None,
                    use_pypi=not a.no_pypi, force=a.force, ref=a.ref)
    except OnboardError as e:
        print(f"REFUSED (nothing registered): {e}")
        return 1
    m = r["manifest"]
    print(f"registered {r['name']} at {r['tag']} (" + ("pinned to a COMMIT, not a release" if r.get("pinned_to") == "commit" else f"tag chosen: {r['tag_how']}") + ")")
    if r.get("pinned_to") == "commit": print(f"  SNAPSHOT    : branch '{r['ref']}', commit {r['commit'][:7]}, committed {r['commit_date'][:10]}. Docs may have moved on; version-specific claims cannot be tied to a release.")
    print(f"  docs folder : {r['docs']}  ({r['files'] if r['files'] is not None else 'n/a'} files; file types {r['suffixes']})")
    if r["candidates"]: print(f"  considered  : {r['candidates']}" + (f"; descended via {r['descended']}" if r["descended"] else ""))
    print(f"  snapshot    : {m['pages']} pages, {m['words']} words, sha256 {m['content_sha256'][:12]}...")
    if r.get("link"): print(f"  link        : {r['link']['via']}: " + "; ".join(r["link"]["notes"]))
    print(f"  code check  : {'pip package ' + r['pip'] if r['pip'] else 'not available (' + str(r.get('pip_note') or 'no Python package found') + '); answers still work'}")
    for note in r.get("content_notes") or []: print(f"  NOTE: {note}")
    ad = r.get("autodoc")
    if ad and ad["share"] >= 0.10:
        print(f"  NOTE: {ad['pages_with_autodoc']} of {ad['pages']} pages ({ad['share']:.0%}) use autodoc directives: their descriptions are pulled from source-code docstrings at build time and are NOT in the text this tool reads, so API-reference questions may be refused.")
    if r["tag_how"] not in ("strict", "given", "from link"):
        print(f"  NOTE: tag scheme is '{r['tag_how']}' (a monorepo-style tag); check it is the right package, or pass --tag")
    print(f"  try         : .venv/bin/pinned-docs ask --lib {r['name']} \"your question\"")
    from .runlog import log_run
    log_run(f"pinned-docs add {a.repo}", f"registered {r['name']} {r['tag']}: {m['pages']} pages, docs={r['docs']} {r['suffixes']}")
    return 0


def code_status_line(cc: dict | None) -> str:
    """One line saying what happened to the snippet, including WHETHER IT RAN IN THE OS SANDBOX."""
    if not cc: return "NOT run-checked; use --run-code"
    if cc.get("status") in ("CODE_UNSAFE", "CODE_NOT_RUN"): return f"{cc['status']}: {cc['detail']}. The snippet was NOT executed"
    if cc.get("status") == "CODE_ERROR" and cc.get("detail", "").startswith("SyntaxError"): return f"{cc['status']}: {cc['detail']}. The snippet was not executed"
    box = "inside the OS sandbox" if cc.get("sandboxed") else "NOT sandboxed (only the static guard applied)"
    return (f"{cc['status']}: {cc['detail']}; ran against {cc.get('ran_against', '-')}, {box}. "
            "This shows it ran, not that it is correct")


def second_pass_note(res: dict) -> str:
    """What the automatic retry with more passages did, when it was tried and did not produce an answer."""
    sp = res.get("second_pass")
    if not sp: return ""
    k = sp["k"]
    if sp["status"] == "REFUSED": return f"(a retry with {k} passages also refused)"
    if sp["status"] == "REJECTED":
        return (f"(a retry with {k} passages produced an answer whose quotes could not be verified on the cited pages, so it was withheld; "
                "try naming the specific method, option or term you expect, which helps the search)")
    return f"(a retry with {k} passages ended with status {sp['status']})"


def code_check(lib: dict, code: str, root, runner=None, sandbox: str = "require") -> dict:
    """Run a snippet against the pinned version, or say plainly why it was not run."""
    from .coderun import pip_spec, run_snippet, venv_python
    spec = pip_spec(lib)
    if spec is None:
        return {"status": "CODE_NOT_RUN", "detail": f"no pip mapping for {lib['name']} yet (not implemented)", "stdout": "", "stderr": ""}
    try:
        py = venv_python(spec, root / "data" / "venvs")
    except Exception as e:  # network down, bad pin, no venv module
        return {"status": "CODE_NOT_RUN", "detail": f"could not build venv for {spec}: {e}", "stdout": "", "stderr": ""}
    r = (runner or run_snippet)(code, py, lib_module=lib["pip"], sandbox=sandbox); r["ran_against"] = spec
    return r


def _ask(a) -> int:
    import datetime, pathlib
    from .agent import Agent
    from .models import ClaudeCLI, Replay
    root = pathlib.Path(__file__).resolve().parents[2]
    lock = {l["name"]: l for l in json.load(open(root / "data/libraries.lock.json"))["libraries"]}
    if a.lib not in lock:
        by_repo = [n for n, l in lock.items() if l.get("repo") == a.lib and "@" not in n]
        from .onboard import OnboardError, auto_onboard, looks_like_repo
        if by_repo and (not a.project or a.no_onboard): a.lib = by_repo[0]      # with --project, go through onboarding so it can pin YOUR version
        elif a.no_onboard or not looks_like_repo(a.lib):
            hint = "" if looks_like_repo(a.lib) else "; to onboard a new library give owner/repo or a git URL (a bare name cannot be mapped to a repository)"
            print(f"ERROR: unknown library {a.lib!r}; registered: {', '.join(sorted(lock))}{hint}", file=sys.stderr); return 2
        else:
            print(f"{a.lib} is not registered: onboarding it first (downloads only its docs folder)...")
            try:
                r = auto_onboard(a.lib, root, project=a.project, ref=a.ref)
            except OnboardError as e:
                res = {"question": a.question, "lib": a.lib, "status": "ONBOARD_REFUSED", "reason": str(e), "retrieved": [], "attempts": [], "model": "not called",
                       "date": datetime.datetime.now().isoformat(timespec="seconds")}
                out = root / "output/runs"; out.mkdir(parents=True, exist_ok=True)
                f = out / f"{res['date'].replace(':','')}-onboard-refused.json"; f.write_text(json.dumps(res, indent=2))
                from .runlog import log_run
                log_run(f"pinned-docs ask --lib {a.lib}", f"ONBOARD_REFUSED: {str(e)[:120]}; model not called; record `{f.relative_to(root)}`")
                print(f"[ONBOARD_REFUSED] {a.lib}: nothing was registered and the model was not called.\n  {e}"); return 1
            _print_onboard(r); a.lib = r["name"]
            lock = {l["name"]: l for l in json.load(open(root / "data/libraries.lock.json"))["libraries"]}
    lib = lock[a.lib]
    vcheck = None
    if a.project:
        from .versions import version_check
        vcheck = version_check(lib, a.project)
        if vcheck["blocks"] and not a.allow_version_mismatch:
            res = {"question": a.question, "lib": a.lib, "version": lib["tag"], "retrieved": [], "attempts": [], "status": "VERSION_MISMATCH",
                   "version_check": vcheck, "model": "not called",
                   "date": datetime.datetime.now().isoformat(timespec="seconds")}
            out = root / "output/runs"; out.mkdir(parents=True, exist_ok=True)
            f = out / f"{res['date'].replace(':','')}-{a.lib}.json"; f.write_text(json.dumps(res, indent=2))
            from .runlog import log_run
            log_run(f"pinned-docs ask --lib {a.lib} --project ...", f"VERSION_MISMATCH ({vcheck['verdict']}); model not called; record `{f.relative_to(root)}`")
            print(f"[VERSION_MISMATCH] {a.lib}: the pinned docs ({lib['tag']}) may not describe what your project uses. The model was not called.")
            print(f"  {vcheck['detail']}")
            if vcheck.get("fix"): print(f"  to get docs for your version:  {vcheck['fix']}")
            print("  to answer from the pinned docs anyway:  add --allow-version-mismatch")
            return 1
    pages = load_snapshot(root / "data/snapshots" / a.lib, lib["docs"], tuple(lib.get("suffixes", [".md", ".mdx", ".rst"])))
    model = Replay(a.replay) if a.replay else ClaudeCLI(a.model)
    from .snapshot import include_context, load_changelogs, load_examples
    history = load_changelogs(root / "data/snapshots" / a.lib) if not a.no_history else {}
    examples = load_examples(root / "data/snapshots" / a.lib, lib["examples"]) if a.examples and lib.get("examples") else {}
    if a.examples and not lib.get("examples"): print(f"note: --examples given but {a.lib} has no example folder registered; run `pinned-docs examples --lib {a.lib}` first", file=sys.stderr)
    res = Agent(a.lib, lib["tag"], pages, model, k=a.k, refusal_retry_k=a.retry_k, history_pages=history, coverage=a.coverage, per_part=a.per_part, example_pages=examples, example_context=include_context(pages, examples) if examples else None).ask(a.question)
    res["history_files"] = sorted(history)
    res["version_check"] = vcheck or {"verdict": "NOT_CHECKED", "detail": "no --project given"}
    res["snapshot"] = lib["manifest"]; res["model"] = "replay" if a.replay else (a.model or "claude -p default")
    if a.run_code and (res.get("answer") or {}).get("code"):
        res["code_check"] = code_check(lib, res["answer"]["code"], root, sandbox="auto" if a.allow_unsandboxed else "require")
    res["date"] = datetime.datetime.now().isoformat(timespec="seconds")
    out = root / "output/runs"; out.mkdir(parents=True, exist_ok=True)
    f = out / f"{res['date'].replace(':','')}-{a.lib}.json"; f.write_text(json.dumps(res, indent=2))
    with open(root / "RUN_LOG.md", "a") as log:
        log.write(f"| {res['date']} | `ask --lib {a.lib}` {a.question[:60]!r} ({res['model']}) | {res['status']}; record `{f.relative_to(root)}` |\n")
    if a.json: print(json.dumps(res, indent=2))
    else:
        print(f"[{res['status']}] {a.lib} {lib['tag']}  (record: {f.relative_to(root)})")
        if res.get("history_passages"):
            print(f"(history-type question: {res['history_passages']} passage(s) from the changelog {', '.join(res.get('history_files', []))} were searched too; a version number in a claim may come from the section title shown to the model, which a quote does not contain)")
        if res.get("example_passages"):
            print(f"(code question: {res['example_passages']} example file(s) from {', '.join(lib['examples'])}/, which the docs include from outside the docs folder, were searched too; a quote from one is verified against that file)")
        if res.get("answered_on_second_pass"): print(f"(the first {res['first_pass']['k']} passages led to a refusal; this answer comes from a retry with {a.retry_k} passages: read the quotes closely)")
        if lib.get("pinned_to") == "commit":
            print(f"docs source: a SNAPSHOT of '{lib.get('ref')}' at commit {str(lib.get('commit'))[:7]} ({str(lib.get('commit_date'))[:10]}), NOT a release: it may differ from the version you use")
        if vcheck is None: print("version not checked: pass --project DIR to compare the docs' version with the one your project uses")
        else: print(f"version check: {vcheck['verdict']}: {vcheck['detail']}" + ("  (answering anyway)" if vcheck["blocks"] else ""))
        ans = res.get("answer") or {}
        nwarn = sum(bool(k.get("warnings")) for a_ in res["attempts"][-1:] for k in a_.get("check", {}).get("claims", []))
        if res["status"] == "QUOTES_FOUND" and nwarn:
            print(f"{nwarn} claim(s) carry a WARNING below: the claim names something its quote does not contain, or the quote is cut off.")
        if res["status"] == "QUOTES_FOUND":
            print("Every quote below exists on the cited page. That does NOT mean each claim is supported by its quote; read the quotes.")
            chk = res["attempts"][-1]["check"]["claims"]
            for c, k in zip(ans["claims"], chk):
                h = k.get("context", "")
                print(f"- {c['text']}\n    > {c['quote']}\n    ({c['source']})")
                if h: print(f"    table header (found by the checker): {h}")
                for w in k.get("warnings", []): print(f"    WARNING: {w}")
            if a.coverage:
                nc = res.get("not_covered") or []
                if nc: print("\nNOT COVERED by the excerpts (the model's own list; not checked against the docs): " + "; ".join(nc))
                else: print("\n(the model lists no unanswered part of the question; that list is its own report and is not checked)")
                if res.get("unaddressed_sentences"): print("no claim touches these parts of your question (model-free check): " + " | ".join(res["unaddressed_sentences"]))
            if ans.get("code"):
                cc = res.get("code_check")
                print("\ncode (" + code_status_line(cc) + "):\n" + ans["code"])
                if cc and cc.get("stdout"): print("output:\n" + cc["stdout"].rstrip())
        elif res["status"] == "REFUSED":
            print(ans["refusal"])
            if second_pass_note(res): print(second_pass_note(res))
        elif res["status"] == "REJECTED":
            print("The model's answer failed the quote check twice, so it is not shown as an answer:")
            for x in res["attempts"][-1]["failures"]: print(" -", x)
        elif res["status"] == "ERROR": print(res["error"])
        elif res["status"] == "NO_CONTEXT": print(res.get("reason") or "Retrieval found nothing in the pinned docs for this question; the model was not called.")
    return 0 if res["status"] in ("QUOTES_FOUND", "REFUSED") else 1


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
    ad = sub.add_parser("add", help="onboard a library: find its latest stable tag and docs folder, fetch, check, register")
    ad.add_argument("repo", help="owner/repo, a git URL, or a local path")
    ad.add_argument("--name"); ad.add_argument("--tag"); ad.add_argument("--docs", help="docs folder inside the repo (skips detection)")
    ad.add_argument("--suffixes", help="comma-separated, e.g. .md,.rst (skips detection of file types)")
    ad.add_argument("--no-pypi", action="store_true", help="do not look the name up on PyPI (offline)")
    ad.add_argument("--force", action="store_true", help="replace an existing registration of the same name")
    ad.add_argument("--ref", help="for a docs-only repository with no release tags: pin the docs to this branch's CURRENT COMMIT (HEAD = default branch). A dated snapshot, not a release")
    vv = sub.add_parser("versions", help="show which version of each registered library a project uses, vs the pinned docs")
    vv.add_argument("project", help="a project folder with requirements.txt / pyproject.toml / package.json / go.mod / lockfiles")
    ex = sub.add_parser("examples", help="fetch the folder of example files that a registered library's docs include from outside the docs folder")
    ex.add_argument("--lib", required=True); ex.add_argument("--dir", help="the folder (default: the one the include directives point at most)")
    q = sub.add_parser("ask", help="answer a question from a pinned snapshot, with checked quotes")
    q.add_argument("question")
    q.add_argument("--lib", required=True, help="a registered name (data/libraries.lock.json), or owner/repo or a git URL to onboard it first")
    q.add_argument("--replay", help="recorded replies JSON (offline; no model)")
    q.add_argument("--model", help="model name passed to claude -p")
    q.add_argument("--ref", help="with an owner/repo that has no release tags: pin the docs to this branch's current commit (a snapshot, not a release)")
    q.add_argument("--no-onboard", action="store_true", help="never download anything: --lib must already be registered")
    q.add_argument("--run-code", action="store_true",
                   help="run the answer's snippet in a throwaway venv with the library pinned (guarded, NOT a sandbox)")
    q.add_argument("--allow-unsandboxed", action="store_true",
                   help="with --run-code: run even when no OS sandbox exists (static guard only; the guard was bypassed in testing)")
    q.add_argument("--k", type=int, default=6, help="how many passages the model is shown (default 6; more raises the chance the answer is among them, and the prompt size)")
    q.add_argument("--history", action="store_true", help="(now the default, accepted for old scripts) for history-type questions also search the library's root-level changelog")
    q.add_argument("--no-history", action="store_true", help="do not search the changelog for history-type questions (it is searched by default since the second pre-registered test; see docs/LIBRARY_AGNOSTIC.md section 22)")
    q.add_argument("--coverage", action="store_true", help="ask the model to list the parts of a multi-part question the excerpts do not answer, and print them. OFF by default: in the pre-registered test (data/coverage_adoption_rule.json) it often listed gaps on questions the docs fully answer")
    q.add_argument("--examples", action="store_true", help="for questions that ask for code, also search the example files the docs include from outside the docs folder (FastAPI's docs_src/). Needs `pinned-docs examples --lib NAME` once. OFF by default until its pre-registered test (data/examples_adoption_rule.json) is run")
    q.add_argument("--per-part", action="store_true", help="for a question with several parts (sentences, 'also ...'), retrieve passages for each part separately so one part cannot crowd out the other. OFF by default until its pre-registered test (data/per_part_adoption_rule.json) is run")
    q.add_argument("--retry-k", type=int, default=20, help="if the model refuses, retry once showing it this many passages (default 20; 0 = off). Costs one extra model call per refusal")
    q.add_argument("--project", help="project folder to read your dependency versions from; stops (VERSION_MISMATCH) if the docs do not match")
    q.add_argument("--allow-version-mismatch", action="store_true", help="with --project: answer anyway, with a warning")
    q.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "manifest":
            print(json.dumps(manifest(a.snapshot, a.docs_subdir, tuple(a.suffixes.split(","))), indent=2))
            return 0
        if a.cmd == "add":
            return _add(a)
        if a.cmd == "examples":
            from .onboard import OnboardError, add_examples
            try: r = add_examples(a.lib, a.dir)
            except OnboardError as e: print(f"ERROR: {e}", file=sys.stderr); return 2
            print(f"{r['name']}: example folder '{r['folder']}' ({r['references']} include directive(s) point at it): {r['files']} files, {r['words']} words. Use `ask --examples`.")
            return 0
        if a.cmd == "versions":
            return _versions(a)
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
