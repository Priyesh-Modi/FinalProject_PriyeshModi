"""Claim-vs-quote anchor check. Model-free, deterministic, and deliberately narrow.

An *anchor* is a specific, checkable thing a claim names: a backticked span, snake_case,
dotted name, CamelCase name, a call like foo(), or a dotted version number (2.8).
If a claim names an anchor whose words do not appear in the claim's OWN quote, the claim
says something its evidence does not show. This cannot tell whether a quote *supports* a
claim, only whether the quote even contains the things the claim names. Absence of a
flag is therefore NOT evidence of support.
"""
from __future__ import annotations

import re

_WORD = re.compile(r"[A-Za-z0-9_]+")
_PATTERNS = [
    re.compile(r"`([^`]+)`"),                                  # backticked span
    re.compile(r"\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)\b"),      # dotted name
    re.compile(r"\b([A-Za-z]+_[A-Za-z0-9_]+)\b"),              # snake_case
    re.compile(r"\b([A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)+)\b"),    # CamelCase
    re.compile(r"\b(\w+)\(\)"),                                 # call()
]
_VERSION = re.compile(r"(?<![\d.])\d+\.\d+(?:\.\d+)?(?![\d])")  # also matches the 2.8 in v2.8
_COMMON = {"None", "True", "False", "Python", "JSON", "TypeError", "ValueError", "e.g", "i.e", "etc"}


def anchors(claim: str) -> list[str]:
    found: list[str] = []
    for pat in _PATTERNS:
        for m in pat.finditer(claim):
            a = m.group(1).strip()
            if len(a) >= 3 and a not in _COMMON and a not in found:
                found.append(a)
    for m in _VERSION.finditer(claim):
        if m.group(0) not in found: found.append(m.group(0))
    return found


def unanchored(claim: str, quote: str) -> list[str]:
    """Anchors in `claim` whose word-parts are not all present in `quote`."""
    qtok = set(_WORD.findall(quote))
    qtext = quote
    missing = []
    for a in anchors(claim):
        if _VERSION.fullmatch(a):
            ok = a in qtext
        else:
            ok = all(t in qtok for t in _WORD.findall(a))
        if not ok: missing.append(a)
    return missing


# Words a sentence cannot end on. A quote ending on one was cut mid-sentence, usually at a
# line break, just before the noun the claim depends on.
_DANGLING = {"the", "a", "an", "of", "to", "and", "or", "in", "into", "for", "from", "with", "by", "on",
             "at", "as", "that", "which", "is", "are", "be", "will", "can", "this", "these", "if", "when",
             "than", "but", "so", "such", "its", "their", "your", "you", "you'll", "it's", "not", "no"}


def truncated(quote: str) -> bool:
    q = quote.strip()
    if q.endswith((",", ":", ";", "(", "-")):
        return True
    words = re.findall(r"[A-Za-z']+", q)
    return bool(words) and words[-1].lower() in _DANGLING and not q.endswith((".", "!", "?", "|", "`", ")"))


# --- topical overlap: does the quote even talk about what the claim says? -----------------
_STOP = set("the a an and or of to in on for with by is are was were be been this that these those it its as at from "
            "not no can will would should may might also than then there their they them have has had does do did "
            "which when where what how into over under more most such only both each other any all one two use used "
            "using see".split())
LOW_OVERLAP = 0.15  # chosen after looking at 127 real claims (reports/break/4c, 4d), so optimistic


def _content_words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z0-9_]{3,}", s.lower()) if w not in _STOP}


def overlap(claim: str, quote: str) -> float:
    """Share of the claim's content words that also appear in its quote (1.0 if the claim has none)."""
    c = _content_words(claim)
    return len(c & _content_words(quote)) / len(c) if c else 1.0
