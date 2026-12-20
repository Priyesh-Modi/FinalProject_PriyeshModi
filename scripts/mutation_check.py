#!/usr/bin/env python3
"""Does the quote checker catch broken quotes?  Seeded, reproducible.

Takes real sentences from a snapshot (controls, must PASS), breaks each in a known
way (mutants, must FAIL), and reports both error rates. A mutant that is still a
verbatim substring of its page is not a broken quote, so it is excluded and counted.

usage: mutation_check.py SNAPSHOT_DIR [--n 300] [--seed 7] [--out reports/mutation.json]
"""
import argparse, json, random, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pinned_docs.quotes import check_quote, normalize
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_snapshot, manifest

SENT = re.compile(r"(?<=[.!?])\s+")
SWAPS = {"use": "avoid", "is": "was", "are": "were", "can": "cannot", "will": "will not",
         "before": "after", "after": "before", "must": "may", "all": "some", "new": "old",
         "v2": "v1", "v1": "v2", "true": "false", "false": "true"}

def sentences(pages):
    """Sentences taken verbatim from the raw page text (whitespace-normalised only).
    Sentences containing Markdown/HTML/code syntax are skipped rather than rewritten,
    so every control is a true substring of its page and every mutant starts from one."""
    out = []
    for path, text in pages.items():
        text = re.sub(r"```.*?```", " \u0000 ", text, flags=re.S)  # sentinel: never join across a fence
        for s in SENT.split(normalize(text)):
            if 8 <= len(s.split()) <= 30 and not re.search(r"[#>|*`\[\]<{}_]", s) and s[0].isupper() and "\u0000" not in s:
                out.append((path, s))
    return out

def m_swap(s, rng):
    w = s.split()
    idx = [i for i, x in enumerate(w) if x.lower().strip(",.;:") in SWAPS]
    if not idx: return None
    i = rng.choice(idx); k = w[i].lower().strip(",.;:")
    w[i] = SWAPS[k]; return " ".join(w)
def m_number(s, rng):
    nums = list(re.finditer(r"\d+", s))
    if not nums: return None
    m = rng.choice(nums); return s[:m.start()] + str(int(m.group()) + 1) + s[m.end():]
def m_negate(s, rng):
    w = s.split()
    for i, x in enumerate(w):
        if x in ("is", "are", "can", "will", "should", "does", "do"):
            w.insert(i + 1, "not"); return " ".join(w)
    return None
def m_insert(s, rng):
    w = s.split(); i = rng.randrange(1, len(w) - 1)
    w.insert(i, rng.choice(["always", "silently", "automatically", "never"])); return " ".join(w)
def m_drop_word(s, rng):
    w = s.split(); i = rng.randrange(1, len(w) - 1); del w[i]; return " ".join(w)
def m_case(s, rng):
    w = s.split(); i = rng.randrange(len(w)); w[i] = w[i].swapcase(); return " ".join(w)

MUTATORS = {"word_swap": m_swap, "number_change": m_number, "negation": m_negate,
            "word_insert": m_insert, "word_drop": m_drop_word, "case_change": m_case}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("snapshot")
    ap.add_argument("--n", type=int, default=300); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="reports/mutation.json"); ap.add_argument("--docs-subdir", default="docs"); ap.add_argument("--suffixes", default=".md,.mdx,.rst"); a = ap.parse_args()
    sfx = tuple(a.suffixes.split(",")); pages = load_snapshot(a.snapshot, a.docs_subdir, sfx); rng = random.Random(a.seed)
    sents = sentences(pages); rng.shuffle(sents); sents = sents[:a.n]
    paths = sorted(pages)
    controls_pass = 0
    per = {k: {"valid_mutants": 0, "caught": 0, "excluded_still_verbatim": 0, "not_applicable": 0} for k in MUTATORS}
    wrong_src = {"valid_mutants": 0, "caught": 0}
    misses = []
    for path, s in sents:
        if check_quote(s, path, pages).ok: controls_pass += 1
        else: misses.append({"kind": "control_rejected", "source": path, "quote": s})
        for name, fn in MUTATORS.items():
            mut = fn(s, rng)
            if mut is None: per[name]["not_applicable"] += 1; continue
            if normalize(mut) in normalize(pages[path]): per[name]["excluded_still_verbatim"] += 1; continue
            per[name]["valid_mutants"] += 1
            if not check_quote(mut, path, pages).ok: per[name]["caught"] += 1
            else: misses.append({"kind": name, "source": path, "quote": mut})
        other = rng.choice([p for p in paths if p != path])        # right text, wrong citation
        if normalize(s) not in normalize(pages[other]):
            wrong_src["valid_mutants"] += 1
            if not check_quote(s, other, pages).ok: wrong_src["caught"] += 1
            else: misses.append({"kind": "wrong_source", "source": other, "quote": s})
    rep = {"snapshot": manifest(a.snapshot, a.docs_subdir, sfx), "seed": a.seed, "controls": len(sents),
           "controls_passed": controls_pass, "false_reject_rate": round(1 - controls_pass / len(sents), 4),
           "mutators": per, "wrong_source": wrong_src, "misses": misses[:20]}
    tv = sum(v["valid_mutants"] for v in per.values()) + wrong_src["valid_mutants"]
    tc = sum(v["caught"] for v in per.values()) + wrong_src["caught"]
    rep["total_valid_mutants"], rep["total_caught"] = tv, tc
    rep["catch_rate"] = round(tc / tv, 4) if tv else None
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=2)); print(json.dumps({k: v for k, v in rep.items() if k != "misses"}, indent=2))
    print(f"misses recorded: {len(misses)} (first 20 in {a.out})")
    log_run("scripts/mutation_check.py " + " ".join(sys.argv[1:]), f"controls {controls_pass}/{len(sents)}; mutants caught {tc}/{tv}; `{a.out}`")
    return 0 if tc == tv and controls_pass == len(sents) else 1

if __name__ == "__main__":
    sys.exit(main())
