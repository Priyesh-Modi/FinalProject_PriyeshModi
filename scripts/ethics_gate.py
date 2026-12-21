#!/usr/bin/env python3
"""Ethics gate. If it fails, the run does not happen (exit code 1).

(a) PRIVACY: no secret-shaped strings, home-directory paths, credentials files, downloaded snapshots or
    oversized files tracked or about to be committed; .gitignore covers the private/generated paths; the
    code never reads an API key.
(b) HONESTY: every figure in data/claims_ledger.json is recomputed from its record and compared with the
    stated value; the README/docs must still contain the numbers the ledger says they state; current docs
    must not call an answer "verified"; the recipe/card pair must match the code (check_pair.py); the
    attestation must not be signed by this tool.

It never certifies honesty. It reports which checks passed. A human signs docs/ATTESTATION.md.

usage: ethics_gate.py [--log]      (--log appends a row to RUN_LOG.md)
"""
import argparse, datetime, json, re, subprocess, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
results = []   # (kind, name, status, detail)   status: PASS | FAIL | WARN


def rec(kind, name, ok, detail="", warn=False):
    results.append((kind, name, "WARN" if (not ok and warn) else ("PASS" if ok else "FAIL"), detail))


def sh(*args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True).stdout


# ---------------------------------------------------------------- (a) privacy
SECRET = re.compile(r"sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[bp]-[A-Za-z0-9-]{10,}|BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY")
HOMEPATH = re.compile(r"/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|claude-501")
KEYREAD = re.compile(r"environ\s*(?:\[|\.get\()\s*[\"'][A-Z0-9_]*API_KEY|getenv\(\s*[\"'][A-Z0-9_]*API_KEY")
REQUIRED_IGNORES = ["data/snapshots/", "data/venvs/", "output/", ".env", ".venv/"]


def privacy():
    tracked = [f for f in sh("git", "ls-files").splitlines() if f]
    untracked = [f for f in sh("git", "ls-files", "--others", "--exclude-standard").splitlines() if f]
    staged = [f for f in sh("git", "diff", "--cached", "--name-only").splitlines() if f]
    scan = sorted(set(tracked) | set(untracked) | set(staged))
    rec("privacy", "files in scope (tracked + staged + untracked-not-ignored)", True, f"{len(scan)} files")
    hits_secret, hits_path = [], []
    for f in scan:
        p = ROOT / f
        if not p.is_file() or p.stat().st_size > 5_000_000: continue
        try: t = p.read_text(errors="ignore")
        except OSError: continue
        if f == "scripts/ethics_gate.py": continue   # this file contains the patterns themselves
        if SECRET.search(t): hits_secret.append(f)
        if HOMEPATH.search(t): hits_path.append(f)
    rec("privacy", "no secret-shaped strings", not hits_secret, ", ".join(hits_secret))
    rec("privacy", "no home-directory or scratch paths", not hits_path, ", ".join(hits_path))
    bad = [f for f in scan if re.search(r"(^|/)(\.env[^/]*|.*\.pem|.*\.key|id_rsa.*|credentials.*\.json)$", f)
           or f.startswith(("data/snapshots/", "data/venvs/", "output/", ".venv/"))]
    rec("privacy", "no credential files, snapshots, venvs or generated output in scope", not bad, ", ".join(bad[:5]))
    big = [f for f in scan if (ROOT / f).is_file() and (ROOT / f).stat().st_size > 5_000_000]
    rec("privacy", "no file over 5 MB in scope", not big, ", ".join(big))
    gi = (ROOT / ".gitignore").read_text() if (ROOT / ".gitignore").exists() else ""
    missing = [x for x in REQUIRED_IGNORES if x not in gi]
    rec("privacy", ".gitignore covers private/generated paths", not missing, "missing: " + ", ".join(missing))
    reads = []
    for f in scan:
        if f.startswith(("src/", "scripts/")) and f.endswith(".py") and f != "scripts/ethics_gate.py":
            if KEYREAD.search((ROOT / f).read_text(errors="ignore")): reads.append(f)
    rec("privacy", "code never reads an API key", not reads, ", ".join(reads))
    names = [f for f in scan if re.search(r"transcript|conversation|chat[-_]?export", f, re.I)]
    rec("privacy", "no transcript-like file names", not names, ", ".join(names))
    rec("privacy", "working tree: nothing staged or untracked outside .gitignore beyond this commit",
        not (untracked or staged), f"untracked={untracked[:4]} staged={staged[:4]}", warn=True)
    authors = Counter(sh("git", "log", "--format=%an <%ae>").splitlines())
    rec("privacy", "commit author identities (HUMAN DECISION: public repos show these)", False,
        "; ".join(f"{a} x{n}" for a, n in authors.items()), warn=True)


# ---------------------------------------------------------------- (b) honesty
def jget(file, path):
    o = json.load(open(ROOT / file))
    for k in path.split("."):
        o = o[int(k)] if isinstance(o, list) else o[k]
    return o


def py_all_libs():
    rows = json.load(open(ROOT / "reports/all_libraries.json"))
    runs = [v for r in rows for v in r["seeds"].values()]
    return (f"{len(runs)} runs, {sum(v['controls'] - v['controls_passed'] for v in runs)} rejected controls, "
            f"{sum(v['valid_mutants'] - v['caught'] for v in runs)} missed mutants")


def _evals():
    out = {}
    for f in sorted((ROOT / "reports/eval").glob("*/results.json")):
        d = json.load(open(f)); out.setdefault(d["meta"]["eval_file"], []).extend(d["rows"])
    return out


def py_eval(key, who):
    rows = _evals()[key]
    return f"{sum(r[who]['score']['pass'] for r in rows)}/{len(rows)}"


def py_anchor(lib):
    rows = [r for r in json.load(open(ROOT / "reports/anchor_eval.json")) if r["lib"] == lib]
    return f"{len(rows)} claims, {sum(bool(r['missing']) for r in rows)} flagged"


def py_labels():
    L = json.load(open(ROOT / "data/eval/anchor_labels.json"))
    n = len(L["labels"]["UNSUPPORTED"]) + len(L["labels"]["TRUNCATED"]) + len(L["truncation_check_extra_labels"]["matters"])
    return f"{n} claims with a real evidence problem"


def py_flask_claims():
    d = json.load(open(next((ROOT / "reports/eval").glob("*flask/results.json"))))
    n = w = 0
    for r in d["rows"]:
        a = r["agent"]["result"]
        for k in (a["attempts"][-1].get("check", {}).get("claims", []) if a["status"] in ("QUOTES_FOUND", "VERIFIED") else []):
            n += 1; w += bool(k.get("warnings"))
    return f"{n} claims, {w} warned"


def py_code():
    c = Counter(x["status"] for x in json.load(open(ROOT / "reports/code_check_eval.json")))
    return f"{sum(c.values())} snippets: " + ", ".join(f"{k}={c[k]}" for k in sorted(c))


def py_tests():
    py = ROOT / ".venv/bin/python"
    out = subprocess.run([str(py if py.exists() else sys.executable), "-m", "pytest", "--collect-only", "-q"], cwd=ROOT, capture_output=True, text=True).stdout
    m = re.search(r"(\d+) tests? collected", out)
    return f"{m.group(1)} tests collected" if m else "unknown"


def py_break_guard():
    t = (ROOT / "reports/break/1_guard_bypass.txt").read_text()
    t2 = (ROOT / "reports/break/1b_guard_bypass_after_sandbox.txt").read_text()
    return (f"{t.count('passed the guard')} of 5 passed the guard and ran before; "
            f"{t2.count('leaked=False')} of 5 leaked nothing after the sandbox; canary file written after sandbox: "
            f"{'no' if 'exists: False' in t2 else 'YES'}")


def py_break_prompts():
    n = {f: len(json.load(open(ROOT / f"reports/break/{f}.json"))) for f in ("false_premise", "wrong_version", "pressure")}
    return f"{sum(n.values())} live prompts ({n['false_premise']} false-premise, {n['wrong_version']} wrong-version, {n['pressure']} pressure)"


def py_onboarding():
    rows = json.load(open(ROOT / "reports/onboarding_results_first_run.json")); c = Counter(r["outcome"] for r in rows)
    return f"{len(rows)} candidates: {c['registered']} registered, {c['refused']} refused, {c['error']} error"


def py_predictions():
    c = Counter(re.findall(r"Prediction held: (\w+)", (ROOT / "PREDICTIONS.md").read_text()))
    return f"{sum(c.values())} predictions: held yes={c['yes']}, no={c['no']}, partly={c['partly']}"


def py_questions():
    s = json.load(open(ROOT / "reports/question_gen.json"))
    return f"{len(s)} libraries, {sum(x['kept'] for x in s)} questions"


def py_speed():
    libs = json.load(open(ROOT / "reports/retrieval_benchmark_baseline.json"))["libraries"]
    big = max(libs, key=lambda l: l["chunks"])
    ok_b, ok_q = big["build_s"] < 1.0, max(l["ms_per_query"] for l in libs) < 20
    return f"largest corpus {big['lib']} {big['chunks']} chunks: index build {'under 1s' if ok_b else 'OVER 1s'}; slowest query {'under 20 ms' if ok_q else 'OVER 20 ms'}"


def py_spot():
    d = json.load(open(ROOT / "reports/spot_check/results.json")); c = Counter((r["item"]["kind"], r["result"]["status"]) for rr in d.values() for r in rr)
    return f"{sum(c.values())} questions: answerable QUOTES_FOUND={c[('answerable', 'QUOTES_FOUND')]}, answerable REFUSED={c[('answerable', 'REFUSED')]}, trap REFUSED={c[('trap', 'REFUSED')]}"


def py_spot_labels():
    c = Counter(v["label"] for v in json.load(open(ROOT / "data/eval/spotcheck_labels.json"))["labels"].values())
    return f"{c['SUPPORTED']} supported, {c['WEAK']} weak, {c['WRONG_REFUSAL']} wrong refusal"


def py_spot_warn():
    lab = json.load(open(ROOT / "data/eval/spotcheck_labels.json"))["labels"]
    d = json.load(open(ROOT / "reports/spot_check/results.json")); rows = {r["item"]["id"]: r for rr in d.values() for r in rr}
    def warned(r):
        chk = r["result"]["attempts"][-1].get("check", {}).get("claims", []) if r["result"]["attempts"] else []
        return any(k.get("warnings") for k in chk)
    weak = [i for i, v in lab.items() if v["label"] == "WEAK"]; sup = [i for i, v in lab.items() if v["label"] == "SUPPORTED"]
    return f"{sum(warned(rows[i]) for i in weak)} of {len(weak)} weak answers warned; {sum(warned(rows[i]) for i in sup)} of {len(sup)} supported answers warned"


def py_hit1020():
    a = json.load(open(ROOT / "reports/retrieval_benchmark_baseline.json"))["summary"]["all"]
    return f"{a['macro_hit@10']} and {a['macro_hit@20']}"


def py_paired():
    t = json.load(open(ROOT / "data/benchmark_selection.json"))["tuning_result"]["paired_questions"]
    return f"{t['newly_found']} / {t['newly_lost']}"


def py_calibration():
    t = (ROOT / "PREDICTIONS.md").read_text()
    conf = [int(x) / 100 for x in re.findall(r"Confidence and reason: (\d+)%", t)]; held = re.findall(r"Prediction held: (\w+)", t)
    pairs = [(conf[i], 1 if h == "yes" else 0) for i, h in enumerate(held) if h in ("yes", "no")]
    n = len(pairs)
    return f"{n} yes/no predictions: mean confidence {sum(c for c, _ in pairs) / n:.2f}, share held {sum(y for _, y in pairs) / n:.2f}, Brier {sum((c - y) ** 2 for c, y in pairs) / n:.3f}"


def py_retry():
    d = json.load(open(ROOT / "reports/retry_eval_results.json")); rows = [r for rr in d.values() for r in rr]
    ans = [r for r in rows if r["item"]["kind"] == "answerable"]; trp = [r for r in rows if r["item"]["kind"] == "trap"]
    a6 = sum(r["first"]["status"] == "QUOTES_FOUND" for r in ans); ref = [r for r in ans if r["first"]["status"] == "REFUSED"]
    rec = sum((r["second"] or {}).get("status") == "QUOTES_FOUND" for r in ref); still = len(ref) - rec
    tr = [r for r in trp if r["first"]["status"] == "REFUSED"]; ta = sum((r["second"] or {}).get("status") == "QUOTES_FOUND" for r in tr)
    return (f"{len(rows)} questions: answered at k=6 {a6}, answerable refused at k=6 {len(ref)}, traps refused at k=6 {len(tr)}; "
            f"second pass: answerable recovered {rec}, still refused {still}, traps answered {ta}, traps still refused {len(tr) - ta}")


def py_retry_labels():
    d = json.load(open(ROOT / "data/eval/retry_eval_labels.json")); c = Counter(v["label"] for v in d["second_pass_answers"].values())
    return f"{sum(c.values())} recovered answers: {c['SUPPORTED']} supported, {c['WEAK']} weak; {d['contradicts_docs']} contradict the docs"


def py_autodoc():
    rows = json.load(open(ROOT / "reports/autodoc_exposure.json")); hi = [r for r in rows if r["share"] >= 0.10]
    return f"{len(hi)} of {len(rows)} libraries have autodoc directives on 10%+ of their pages"


def py_adoc():
    lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}["spring-boot"]
    r = json.load(open(ROOT / "reports/adoc_retrieval.json"))["library"]
    return f"spring-boot: {lock['manifest']['pages']} pages ({','.join(lock['suffixes'])}); retrieval hit@6 {r['hit@6']} on {r['questions']} questions"


def py_adoc_labels():
    c = Counter(v["label"] for v in json.load(open(ROOT / "data/eval/spotcheck_adoc_labels.json"))["labels"].values())
    return f"{c['SUPPORTED']} supported, {c['WEAK']} weak of {sum(c.values())}"


def py_links():
    t = (ROOT / "reports/link_support_live.txt").read_text()
    reg = len(re.findall(r"^registered ", t, re.M)); ref = len(re.findall(r"^REFUSED", t, re.M))
    return f"{reg + ref} links: {reg} registered, {ref} refused"


def py_userq():
    t = (ROOT / "reports/user_questions_run.txt").read_text()
    c = Counter(re.findall(r"^\[(QUOTES_FOUND|REFUSED|ONBOARD_REFUSED|VERSION_MISMATCH|NO_CONTEXT)\]", t, re.M))
    return f"10 questions: QUOTES_FOUND={c['QUOTES_FOUND']}, REFUSED={c['REFUSED']}, ONBOARD_REFUSED={c['ONBOARD_REFUSED']}"


def py_history():
    d = json.load(open(ROOT / "reports/history_eval_results.json")); rows = [r for rr in d.values() for r in rr]
    ans = [r for r in rows if r["item"]["kind"] == "answerable"]; trp = [r for r in rows if r["item"]["kind"] == "trap"]
    return (f"{len(ans)} answerable: changelog OFF answered {sum(r['off']['status'] == 'QUOTES_FOUND' for r in ans)}, ON answered "
            f"{sum(r['on']['status'] == 'QUOTES_FOUND' for r in ans)}; traps answered with the changelog ON: {sum(r['on']['status'] == 'QUOTES_FOUND' for r in trp)} of {len(trp)}")


def py_history_labels():
    c = Counter(v["label"] for v in json.load(open(ROOT / "data/eval/history_eval_labels.json"))["on_arm_answers"].values())
    return f"{sum(c.values())} ON answers: {c['SUPPORTED']} supported, {c['WEAK']} weak, {c['WRONG']} wrong"


def py_pin():
    t = (ROOT / "reports/commit_pin_live.txt").read_text()
    pinned = len(re.findall(r"^registered \S+ at \S+@[0-9a-f]{7} \(pinned to a COMMIT, not a release\)", t, re.M))
    snap = len(re.findall(r"^docs source: a SNAPSHOT of", t, re.M))
    return f"{pinned} docs-only repositories pinned to a commit; {snap} answers carried the snapshot notice"


def py_userq2():
    t = (ROOT / "reports/user_questions_run_2.txt").read_text()
    c = Counter(re.findall(r"^\[(QUOTES_FOUND|REFUSED|ONBOARD_REFUSED|VERSION_MISMATCH|NO_CONTEXT)\]", t, re.M))
    return f"10 questions: QUOTES_FOUND={c['QUOTES_FOUND']}, REFUSED={c['REFUSED']}, ONBOARD_REFUSED={c['ONBOARD_REFUSED']}"


def py_nbaudit():
    r = json.load(open(ROOT / "reports/notebook_audit.json"))
    return (f"{r['notebooks']} notebooks, {r['unreadable']} unreadable; {r['source_lines_checked']} source lines checked, {r['source_lines_missing_from_text']} missing; "
            f"{r['output_lines_checked']} output lines checked, {r['output_lines_found_in_text']} leaked into the text")


def py_nblive():
    t = (ROOT / "reports/notebook_live.txt").read_text()
    types = re.search(r"file types (\[[^\]]*\])", t)
    return (f"answered: {'[QUOTES_FOUND]' in t}; file types read: {types.group(1) if types else 'none found'}; "
            f"a verified quote came from a notebook: {bool(re.search(r'[(][^)]*[.]ipynb[)]', t))}")


def py_pipmapped():
    return str(sum(1 for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"] if l.get("pip")))


PY = {k[3:]: v for k, v in globals().items() if k.startswith("py_")}


def extract(e):
    x = e["extract"]; t = x["type"]
    if t == "json": return str(jget(x["file"], x["path"]))
    if t == "json_fraction": return f"{jget(x['file'], x['num'])}/{jget(x['file'], x['den'])}"
    if t == "regex":
        m = re.search(x["pattern"], (ROOT / x["file"]).read_text())
        return m.group(1) if m else "<no match>"
    if t == "py":
        a = x.get("args", [])
        return PY[x["fn"]](*a)
    if t == "doc_contains":   # human judgment: the stated number must be written in the named record
        return e["expected"] if x["text"] in (ROOT / x["file"]).read_text() else f"<'{x['text']}' not found in {x['file']}>"
    raise ValueError(t)


def honesty():
    led = json.load(open(ROOT / "data/claims_ledger.json"))["entries"]
    for e in led:
        try: got = extract(e)
        except Exception as ex: got = f"<error: {type(ex).__name__}: {ex}>"
        rec("honesty", f"ledger {e['id']} [{e['kind']}] {e['statement']}", got == e["expected"],
            f"expected {e['expected']!r}, record gives {got!r}  (source: {e['source']})" if got != e["expected"] else f"{got}  (source: {e['source']})")
        for m in e.get("mentioned_in", []):
            txt = (ROOT / m["file"]).read_text() if (ROOT / m["file"]).exists() else ""
            rec("honesty", f"  doc states ledger {e['id']}", m["text"] in txt, f"{m['file']} must contain {m['text']!r}")
    bad = []
    for f in ["README.md", "recipes/pinned-docs-ask.md", "recipes/pinned-docs-ask.card.md"]:
        p = ROOT / f
        if p.exists():
            for i, line in enumerate(p.read_text().splitlines(), 1):
                if "VERIFIED" in line and not re.search(r"QUOTES_FOUND|earlier|formerly|called|renamed|old", line, re.I):
                    bad.append(f"{f}:{i}")
    rec("honesty", "current docs never call an answer VERIFIED without the QUOTES_FOUND caveat", not bad, ", ".join(bad))
    stale = []
    for f in ["README.md", "docs/ATTESTATION.md", "docs/HONEST_RUN.md", "docs/LIBRARY_AGNOSTIC.md", "recipes/pinned-docs-ask.md", "recipes/pinned-docs-ask.card.md"]:
        p = ROOT / f
        if p.exists():
            for i, line in enumerate(p.read_text().splitlines(), 1):
                if re.search(r"no version detection|version detection (does not exist|is not implemented)|there is no version detection", line, re.I) and not re.search(r"at the time|written before|before version detection existed|update:", line, re.I):
                    stale.append(f"{f}:{i}")
    rec("honesty", "no current doc says version detection does not exist (it was built; the break-attempt record keeps its dated wording)", not stale, ", ".join(stale))
    import check_pair
    for name, ok, detail in check_pair.run():
        rec("honesty", "pair: " + name, ok, detail)
    att = ROOT / "docs/ATTESTATION.md"
    if att.exists():
        t = att.read_text()
        rec("honesty", "attestation exists and is not signed by this tool", "Signed by: Claude" not in t and "Signed by: the assistant" not in t)
        signed = re.search(r"Signed by:\s*(\S.*)", t)
        ok_signed = bool(signed and "________" not in signed.group(1))
        rec("honesty", "attestation signed by a human", ok_signed,
            "" if ok_signed else "UNSIGNED: the human author must sign docs/ATTESTATION.md", warn=True)
    else:
        rec("honesty", "attestation exists", False, "docs/ATTESTATION.md missing")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--log", action="store_true"); ap.add_argument("--table", action="store_true", help="print the ledger as a markdown table and exit"); a = ap.parse_args()
    if a.table:
        print("| ID | Figure | Value | Label | Source record |\n|---|---|---|---|---|")
        for e in json.load(open(ROOT / "data/claims_ledger.json"))["entries"]:
            print(f"| {e['id']} | {e['statement']} | {e['expected']} | {e['kind']} | `{e['source']}` |")
        return 0
    privacy(); honesty()
    for kind in ("privacy", "honesty"):
        print(f"== {kind.upper()} gate")
        for k, name, st, d in results:
            if k == kind: print(f"  [{st}] {name}" + (f"\n         {d}" if d and st != "PASS" else (f"  -> {d}" if d else "")))
    fails = [r for r in results if r[2] == "FAIL"]; warns = [r for r in results if r[2] == "WARN"]
    verdict = "GATE FAILED: the run does not happen" if fails else "gate passed (checks only; this is not a certification of honesty)"
    print(f"\n{len(results)} checks: {len(results) - len(fails) - len(warns)} PASS, {len(warns)} WARN, {len(fails)} FAIL -> {verdict}")
    if a.log:
        with open(ROOT / "RUN_LOG.md", "a") as f:
            f.write(f"| {datetime.datetime.now().isoformat(timespec='seconds')} | `scripts/ethics_gate.py` | {len(fails)} FAIL, {len(warns)} WARN of {len(results)} checks |\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
