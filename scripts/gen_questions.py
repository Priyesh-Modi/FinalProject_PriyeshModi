#!/usr/bin/env python3
"""Generate retrieval-benchmark questions for every registered library, one `claude -p` call per library.

Label it correctly: the QUESTIONS are model-written (model-inference). The KEY is a verbatim sentence from a real docs
passage; a script verifies that, drops questions that copy the passage's wording, and measures vocabulary overlap
(high overlap makes retrieval look easier than it is). What it measures is "does retrieval surface the passage the question
was written from", not "is the answer right" and not "would a real user ask this".

usage: gen_questions.py [--n 15] [--only a,b] [--workers 3]      -> data/eval/auto/<lib>.jsonl, reports/question_gen.json
"""
import argparse, json, random, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.models import ClaudeCLI, ModelError
from pinned_docs.quotes import normalize
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_snapshot

SKIP_PAGE = re.compile(r"(?i)(change|history|release|whats?[-_]?new|news|licen[cs]e|credit|author|contribut|upgrade[-_]notes)")
CODEY = re.compile(r"^\s*(\.\. |```|\||>>>|\$ |#|<|{|\[|import |from |include::|image::|----|====|\.\.\.\.|:[\w-]+:)")
STOP = set("the a an and or of to in on for with by is are was were be been this that these those it its as at from not no can will would should may might also than then there their they them have has had does do did which when where what how into over under more most such only both each other any all one two use used using see you your i we".split())
PROMPT = """You write test questions for a documentation search system.
Below are {n} passages from the documentation of the software library "{lib}" (version {tag}). For EACH passage write ONE question that a developer who has not seen the passage might type into a search box, and whose answer is stated in that passage.
Rules:
- Self-contained: never refer to "the passage", "this page", "the docs" or "the text".
- Use your own words: do not copy any phrase of 4 or more consecutive words from the passage.
- Ask about one concrete fact (a name, a default, a behaviour, a rule, a reason), not "what is this about".
- Also copy, character for character, the ONE sentence of the passage that answers the question, as "answer_sentence".
Reply with only a JSON list: [{{"id": <number>, "question": "...", "answer_sentence": "..."}}, ...]

{passages}
"""


def words(s): return re.findall(r"[a-z0-9_]+", s.lower())
def content(s): return {w for w in words(s) if w not in STOP and len(w) > 2}


def longest_shared_run(q: str, passage: str) -> int:
    qw, pw = words(q), words(passage)
    grams = {tuple(pw[i:i + k]) for k in range(1, 12) for i in range(len(pw) - k + 1)}
    best = 0
    for i in range(len(qw)):
        for k in range(1, len(qw) - i + 1):
            if tuple(qw[i:i + k]) in grams: best = max(best, k)
            else: break
    return best


def passages(pages: dict, n: int, rng: random.Random):
    cands = []
    for path in sorted(pages):
        if SKIP_PAGE.search(path): continue
        good = []
        for para in re.split(r"\n\s*\n", pages[path]):
            lines = [l for l in para.splitlines() if l.strip()]
            if not lines or any(CODEY.match(l) for l in lines[:1]): continue
            if sum(1 for l in lines if l.startswith("    ")) / len(lines) > 0.25: continue
            txt = normalize(para); w = txt.split()
            if not (45 <= len(w) <= 130): continue
            chars = txt.replace(" ", "")
            if sum(c.isalpha() for c in chars) / max(1, len(chars)) < 0.7: continue
            if len(re.findall(r"[.!?](\s|$)", txt)) < 2: continue
            good.append((path, para, txt))
        if good: cands.append(rng.choice(good))
    rng.shuffle(cands)
    return cands[:n]


def parse_list(raw: str):
    i = raw.find("[")
    if i < 0: return None
    try: obj, _ = json.JSONDecoder().raw_decode(raw[i:])
    except json.JSONDecodeError: return None
    return obj if isinstance(obj, list) else None


def one(lib):
    name = lib["name"]
    pages = load_snapshot(ROOT / "data/snapshots" / name, lib["docs"], tuple(lib.get("suffixes", [".md", ".mdx", ".rst"])))
    rng = random.Random(f"bench-{name}")
    ps = passages(pages, N, rng)
    stats = {"lib": name, "passages": len(ps), "kept": 0, "dropped": {}}
    if not ps:
        stats["dropped"]["no_usable_passages"] = 1; return stats, []
    body = "\n\n".join(f"Passage {i}:\n{txt}" for i, (_, _, txt) in enumerate(ps, 1))
    try: raw = ClaudeCLI(timeout=600)(PROMPT.format(n=len(ps), lib=name, tag=lib["tag"], passages=body))
    except ModelError as e:
        stats["dropped"]["model_error"] = str(e)[:120]; return stats, []
    items = parse_list(raw)
    if items is None:
        stats["dropped"]["unparseable_reply"] = 1; return stats, []
    out = []
    for it in items:
        try: i = int(it["id"]) - 1; q = str(it["question"]).strip(); sent = str(it["answer_sentence"]).strip()
        except (KeyError, TypeError, ValueError):
            stats["dropped"]["malformed_item"] = stats["dropped"].get("malformed_item", 0) + 1; continue
        if not 0 <= i < len(ps): stats["dropped"]["bad_id"] = stats["dropped"].get("bad_id", 0) + 1; continue
        path, _, txt = ps[i]
        def drop(why): stats["dropped"][why] = stats["dropped"].get(why, 0) + 1
        if normalize(sent) not in normalize(pages[path]): drop("answer_sentence_not_verbatim"); continue
        if not 5 <= len(q.split()) <= 40: drop("question_length"); continue
        if longest_shared_run(q, txt) >= 6: drop("question_copies_passage"); continue
        cw = content(q)
        out.append({"id": f"{name}-{len(out) + 1:02d}", "lib": name, "question": q, "gold_source": path, "gold_quote": sent,
                    "overlap": round(len(cw & content(txt)) / len(cw), 3) if cw else 0.0,
                    "shared_run": longest_shared_run(q, txt),
                    "origin": "question: model-written (claude -p); key: verbatim sentence from the docs, verified by script"})
        stats["kept"] += 1
    return stats, out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=15); ap.add_argument("--only"); ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args(); N = a.n
    lock = [l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"] if "@" not in l["name"] and l.get("status") == "ok"]
    if a.only: lock = [l for l in lock if l["name"] in a.only.split(",")]
    (ROOT / "data/eval/auto").mkdir(parents=True, exist_ok=True)
    allstats = []
    with ThreadPoolExecutor(a.workers) as ex:
        for stats, out in ex.map(one, lock):
            (ROOT / f"data/eval/auto/{stats['lib']}.jsonl").write_text("".join(json.dumps(o) + "\n" for o in out))
            allstats.append(stats); print(f"{stats['lib']:18} kept {stats['kept']:2}/{stats['passages']:2}  dropped {stats['dropped']}", flush=True)
    # a partial run (--only) must not overwrite the full summary
    out_name = "question_gen.json" if not a.only else "question_gen_" + a.only.replace(",", "+") + ".json"
    json.dump(allstats, open(ROOT / "reports" / out_name, "w"), indent=1)
    log_run("scripts/gen_questions.py " + " ".join(sys.argv[1:]), f"{len(allstats)} libraries; {sum(s['kept'] for s in allstats)} questions kept; `data/eval/auto/`")
