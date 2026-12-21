"""Which parts of a multi-part question did the answer leave out?

Two signals, both ADVISORY (neither is checked against the docs):
  parse_not_covered     the model's own list of parts it says the excerpts do not answer
  unaddressed_sentences model-free: sentences of the question that no claim or code touches
"""
from __future__ import annotations

import re

from .retrieval import tokenize

MAX_ITEMS, MAX_LEN = 8, 120
_SPLIT = re.compile(r"(?<=[.?!])\s+|\s*;\s*|\s+(?:and also|also|as well as)\s+", re.I)


def parse_not_covered(ans: dict) -> list[str]:
    """The model's list, validated: a list of short non-empty strings, else []. Malformed input is dropped, never trusted."""
    raw = ans.get("not_covered")
    if not isinstance(raw, list):
        return []
    out = []
    for x in raw:
        if isinstance(x, str) and x.strip():
            out.append(x.strip()[:MAX_LEN])
    return out[:MAX_ITEMS]


def _content(text: str) -> set[str]:
    return {t for t in tokenize(text) if len(t) >= 4}


def unaddressed_sentences(question: str, ans: dict) -> list[str]:
    """Sentences of a question with >=2 sentences whose content words appear in no claim, quote, or code.
    A one-sentence question returns [] (nothing to compare)."""
    parts = [p.strip() for p in _SPLIT.split(question) if p and len(p.strip()) > 12]
    if len(parts) < 2:
        return []
    covered: set[str] = set()
    for c in ans.get("claims") or []:
        if isinstance(c, dict):
            covered |= _content(str(c.get("text", "")) + " " + str(c.get("quote", "")))
    covered |= _content(str(ans.get("code") or ""))
    out = []
    for p in parts:
        words = _content(p)
        if words and len(words & covered) / len(words) < 0.2:
            out.append(p)
    return out


def split_parts(question: str) -> list[str]:
    """The separate asks inside one question: sentences, ';' and 'also'/'and also'/'as well as' joins, plus ', and how/what/where ...'.
    Pieces shorter than 3 word tokens are dropped. One part (or none) means the question is not multi-part."""
    pieces = re.split(r"(?<=[.?!])\s+|\s*;\s*|\s+(?:and also|also|as well as)\s+|,\s+and\s+(?=(?:how|what|where|when|why|which|can|do|does|is)\b)", question.strip(), flags=re.I)
    parts = [p.strip(" ,") for p in pieces if p and sum(len(t) >= 2 for t in tokenize(p)) >= 3]
    return parts if len(parts) >= 2 else [question]
