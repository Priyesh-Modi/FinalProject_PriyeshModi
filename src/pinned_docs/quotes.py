"""Quote checker. Does NOT trust the model.

A quote passes only if, after collapsing runs of whitespace, it is a verbatim
substring of the cited page in the pinned snapshot. No fuzzy matching: a
near-miss is a FAIL, because a paraphrase presented as a quote is the failure
this tool exists to catch.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

MIN_QUOTE_CHARS = 20   # shorter "quotes" match almost anywhere and prove nothing
MIN_QUOTE_TOKENS = 3   # real word tokens; punctuation such as '|' does not count
MIN_TABLE_TOKENS = 2   # a table row can be terse: `dict()` | `model_dump()`

_WS = re.compile(r"\s+")
_TOKEN = re.compile(r"[A-Za-z0-9_]+")


def normalize(s: str) -> str:
    return _WS.sub(" ", s).strip()


@dataclass(frozen=True)
class QuoteResult:
    ok: bool
    reason: str  # PASS | EMPTY | TOO_SHORT | SOURCE_MISSING | NOT_FOUND | FOUND_ELSEWHERE | TABLE_NO_HEADER
    detail: str = ""
    context: str = ""  # for a table-row quote: the table's header row, found by this code, not the model


def table_header(quote_norm: str, page_text: str) -> str | None:
    """Header row of the Markdown table containing the quoted row, or None if there is none."""
    lines = page_text.splitlines()
    for i, line in enumerate(lines):
        if line.lstrip().startswith("|") and quote_norm in normalize(line):
            top = i
            while top > 0 and lines[top - 1].lstrip().startswith("|"):
                top -= 1
            # a real table: a header row above the quoted row, then a separator row like | --- | --- |
            if top < i and re.fullmatch(r"[\s|:\-]+", lines[top + 1]):
                return normalize(lines[top])
            return None
    return None


def check_quote(quote: str, source: str, pages: dict[str, str]) -> QuoteResult:
    q = normalize(quote or "")
    if not q:
        return QuoteResult(False, "EMPTY")
    is_row = q.startswith("|")
    n_tok = len(_TOKEN.findall(q))
    if len(q) < MIN_QUOTE_CHARS and not is_row or n_tok < (MIN_TABLE_TOKENS if is_row else MIN_QUOTE_TOKENS):
        return QuoteResult(False, "TOO_SHORT", f"{len(q)} chars, {n_tok} word tokens")
    if source not in pages:
        return QuoteResult(False, "SOURCE_MISSING", source)
    if q in normalize(pages[source]):
        if is_row:
            h = table_header(q, pages[source])
            if h is None:
                return QuoteResult(False, "TABLE_NO_HEADER", "table row with no header row found")
            return QuoteResult(True, "PASS", context=h)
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
        warnings = []
        if r.ok:  # warnings never change ok; see anchors.py for what they can and cannot show
            from .anchors import LOW_OVERLAP, overlap, truncated, unanchored
            miss = unanchored(c.get("text", ""), c.get("quote", ""))
            if miss: warnings.append("claim names " + ", ".join(miss) + " but its quote does not contain it")
            if truncated(c.get("quote", "")): warnings.append("quote ends mid-sentence")
            ov = overlap(c.get("text", ""), c.get("quote", ""))
            if ov < LOW_OVERLAP: warnings.append(f"claim shares few content words with its quote (overlap {ov:.2f}); the quote may not be about the claim")
        results.append({"warnings": warnings, "text": c.get("text", ""), "source": c.get("source", ""),
                        "ok": r.ok, "reason": r.reason, "detail": r.detail, "context": r.context})
    return {"ok": all(r["ok"] for r in results), "kind": "answer", "claims": results}
