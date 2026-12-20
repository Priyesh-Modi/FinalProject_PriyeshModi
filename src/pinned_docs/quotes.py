"""Quote checker. Does NOT trust the model.

A quote passes only if, after collapsing runs of whitespace, it is a verbatim
substring of the cited page in the pinned snapshot. No fuzzy matching: a
near-miss is a FAIL, because a paraphrase presented as a quote is the failure
this tool exists to catch.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

MIN_QUOTE_WORDS = 4  # shorter "quotes" match almost anywhere and prove nothing

_WS = re.compile(r"\s+")


def normalize(s: str) -> str:
    return _WS.sub(" ", s).strip()


@dataclass(frozen=True)
class QuoteResult:
    ok: bool
    reason: str  # PASS | EMPTY | TOO_SHORT | SOURCE_MISSING | NOT_FOUND | FOUND_ELSEWHERE
    detail: str = ""


def check_quote(quote: str, source: str, pages: dict[str, str]) -> QuoteResult:
    q = normalize(quote or "")
    if not q:
        return QuoteResult(False, "EMPTY")
    if len(q.split()) < MIN_QUOTE_WORDS:
        return QuoteResult(False, "TOO_SHORT", f"{len(q.split())} words < {MIN_QUOTE_WORDS}")
    if source not in pages:
        return QuoteResult(False, "SOURCE_MISSING", source)
    if q in normalize(pages[source]):
        return QuoteResult(True, "PASS")
    others = [p for p, t in pages.items() if p != source and q in normalize(t)]
    if others:  # real text, wrong citation
        return QuoteResult(False, "FOUND_ELSEWHERE", others[0])
    return QuoteResult(False, "NOT_FOUND")


def check_answer(answer: dict, pages: dict[str, str]) -> dict:
    """Answer contract: {"refusal": str} or {"claims":[{"text","quote","source"}], "code": str|None}.

    Every claim needs a passing quote. An answer with zero claims and no refusal fails.
    """
    if answer.get("refusal"):
        return {"ok": True, "kind": "refusal", "claims": []}
    claims = answer.get("claims") or []
    if not claims:
        return {"ok": False, "kind": "answer", "claims": [],
                "error": "no claims and no refusal"}
    results = []
    for c in claims:
        r = check_quote(c.get("quote", ""), c.get("source", ""), pages)
        results.append({"text": c.get("text", ""), "source": c.get("source", ""),
                        "ok": r.ok, "reason": r.reason, "detail": r.detail})
    return {"ok": all(r["ok"] for r in results), "kind": "answer", "claims": results}
