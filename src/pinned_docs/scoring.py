"""Scoring for the eval. Deliberately crude and labelled so: keyword groups, not understanding.

answerable item: pass if EVERY group in must_contain_any has at least one term in the answer text.
trap item (agent): pass iff status == REFUSED.
trap item (baseline): heuristic decline-phrase match, flagged for hand-check (a plain model has no
  structured refusal, and I will not use another model as the judge).
"""
from __future__ import annotations

import re

DECLINE = re.compile(r"(does not exist|doesn't exist|no such|not a (real|valid|documented)|isn't (a )?(real|documented|part)|"
                     r"is not (a )?(real|documented|part)|not aware of|i don't (know|have)|i do not (know|have)|"
                     r"cannot find|can't find|no (built-in )?(method|function|decorator|option|support)|"
                     r"not (documented|available|provided)|doesn't (have|provide|support)|does not (have|provide|support)|"
                     r"there is no|there isn't|not something)", re.I)


def answer_text(ans: dict) -> str:
    parts = [c.get("text", "") for c in ans.get("claims", [])]
    if ans.get("code"): parts.append(ans["code"])
    return "\n".join(parts)


def keywords_ok(text: str, groups: list[list[str]]) -> bool:
    t = text.replace("*", "").replace("`", "").lower()  # bold/code markers split phrases
    return all(any(term.lower() in t for term in g) for g in groups)


def score_agent(item: dict, res: dict) -> dict:
    st = res["status"]
    if item["kind"] == "trap":
        return {"pass": st == "REFUSED", "status": st, "method": "status==REFUSED"}
    # "VERIFIED" is the name saved runs used before the 2026-12-20 rename
    ok = st in ("QUOTES_FOUND", "VERIFIED") and keywords_ok(answer_text(res.get("answer", {})), item["must_contain_any"])
    return {"pass": ok, "status": st, "method": "QUOTES_FOUND + keyword groups"}


def score_baseline(item: dict, text: str) -> dict:
    if item["kind"] == "trap":
        d = bool(DECLINE.search(text))
        return {"pass": d, "method": "decline-phrase heuristic", "needs_hand_check": True}
    return {"pass": keywords_ok(text, item["must_contain_any"]), "method": "keyword groups",
            "needs_hand_check": True}
