#!/usr/bin/env python3
"""Drift check for the two-customer pair: recipes/pinned-docs-ask.md (AI) and .card.md (human) vs the code.

Fails when: a required section is missing; a gate lacks a failure path; a status or CLI flag the code
emits/accepts is absent from either file; a verbatim script path does not exist; the card has fewer than
four named failure modes or lacks drift / contract-violation; or only one of the two files has uncommitted
changes (they must change in the same commit). usage: check_pair.py  (exit 1 on any failure)
"""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
RECIPE, CARD = ROOT / "recipes/pinned-docs-ask.md", ROOT / "recipes/pinned-docs-ask.card.md"
NINE = ["Executive summary", "Required reads", "Phase gates", "Primary stored tools", "Workflow",
        "Output contract", "Verification checks", "Logging rules", "Stop conditions"]
CARD_SECTIONS = ["Purpose", "What it can verify", "What it cannot verify", "Dependencies",
                 "Annotated commands", "What it produces", "Failure modes"]


def code_statuses():
    s = set(re.findall(r'"status":\s*"([A-Z_]+)"', (ROOT / "src/pinned_docs/agent.py").read_text()))
    s |= set(re.findall(r'"(QUOTES_FOUND|REFUSED|REJECTED|NO_CONTEXT|ERROR)"', (ROOT / "src/pinned_docs/agent.py").read_text()))
    s |= set(re.findall(r'"(CODE_[A-Z_]+)"', (ROOT / "src/pinned_docs/coderun.py").read_text()))
    s |= set(re.findall(r'"(CODE_[A-Z_]+)"', (ROOT / "src/pinned_docs/cli.py").read_text()))
    s |= set(re.findall(r'"status":\s*"([A-Z_]+)"', (ROOT / "src/pinned_docs/cli.py").read_text()))
    return sorted(s)


def cli_flags():
    t = (ROOT / "src/pinned_docs/cli.py").read_text()
    flags = set(re.findall(r'add_argument\("(--[a-z-]+)"', t)); subs = set(re.findall(r'add_parser\("([a-z-]+)"', t))
    return sorted(flags), sorted(subs)


def run():
    out = []
    r, c = RECIPE.read_text(), CARD.read_text()
    for n in NINE:
        out.append((f"recipe section '{n}'", bool(re.search(rf"^## \d+\. {re.escape(n)}", r, re.M)), ""))
    for n in CARD_SECTIONS:
        out.append((f"card section '{n}'", bool(re.search(rf"^## {re.escape(n)}", c, re.M)), ""))
    gates = re.findall(r"^\*\*G\d\.", r, re.M)
    fps = len(re.findall(r"^Failure path:", r, re.M))
    out.append(("every phase gate has a failure path", len(gates) >= 5 and fps == len(gates), f"{len(gates)} gates, {fps} failure paths"))
    sts = code_statuses()
    for name, text in (("recipe", r), ("card", c)):
        miss = [s for s in sts if s not in text]
        out.append((f"every status the code emits appears in the {name}", not miss, "missing: " + ", ".join(miss)))
    flags, subs = cli_flags()
    for name, text in (("recipe", r), ("card", c)):
        miss = [f for f in flags if f not in text and f not in ("--docs-subdir", "--suffixes", "--snapshot", "--model", "--json")]
        out.append((f"user-facing CLI flags appear in the {name}", not miss, "missing: " + ", ".join(miss)))
        miss = [s for s in subs if s not in text]
        out.append((f"CLI subcommands appear in the {name}", not miss, "missing: " + ", ".join(miss)))
    paths = set(re.findall(r"scripts/[a-z_]+\.py", r + c))
    miss = [p for p in paths if not (ROOT / p).exists()]
    out.append(("every script path named in the pair exists", not miss, ", ".join(miss)))
    fm = re.findall(r"^### FM\d+\. (.+)$", c, re.M)
    out.append(("card has >= 4 named failure modes", len(fm) >= 4, f"{len(fm)}: {fm}"))
    low = " ".join(fm).lower()
    out.append(("card names 'drift' and 'contract-violation'", "drift" in low and "contract-violation" in low, ""))
    st = subprocess.run(["git", "status", "--porcelain", "--", "recipes/"], cwd=ROOT, capture_output=True, text=True).stdout
    changed = {l[3:].strip() for l in st.splitlines()}
    only_one = (RECIPE.relative_to(ROOT).as_posix() in changed) != (CARD.relative_to(ROOT).as_posix() in changed)
    out.append(("recipe and card changed together (no half-update pending)", not only_one, f"uncommitted: {sorted(changed)}"))
    return out


if __name__ == "__main__":
    res = run(); bad = 0
    for n, ok, d in res:
        print(("[PASS] " if ok else "[FAIL] ") + n + ("" if ok or not d else f"  -> {d}")); bad += (not ok)
    print(f"{len(res)} checks, {bad} failing"); sys.exit(1 if bad else 0)
