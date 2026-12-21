"""BM25 over verbatim chunks of a pinned snapshot. Pure Python, no dependencies.

A chunk is a raw slice of one page (never rewritten), so a quote taken from a chunk
is a substring of the page and the quote checker can verify it.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

_TOK = re.compile(r"[A-Za-z0-9_]+")
# identifier-looking tokens in a question: dotted names (pydantic.Required), snake_case (model_dump),
# CamelCase (TypeAdapter), or anything written with a call/backticks (dict(), `x`)
_IDENT = re.compile(r"`([^`]+)`|\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)\b|\b([A-Za-z]+_[A-Za-z0-9_]+)\b|\b([A-Z][a-z0-9]+[A-Z]\w*)\b|\b(\w+)\(\)")
DEFAULT_IDENTIFIER_BOOST = 6.0
CHUNK_WORDS = 160


@dataclass(frozen=True)
class Chunk:
    source: str
    index: int
    text: str
    heading: str = ""      # nearest section heading (only filled by by_heading chunking)


def stem(t: str) -> str:
    """Very light suffix stripping (plurals, -ing, -ed) so 'arguments' matches 'argument'. Applied the same way to
    documents and queries, which is what matters; it is not a real stemmer. Identifier-like tokens are left alone."""
    if len(t) < 5 or not t.isalpha(): return t
    if t.endswith("ies"): return t[:-3] + "y"
    if t.endswith("sses"): return t[:-2]
    if t.endswith("ing") and len(t) > 5: return t[:-3]
    if t.endswith("ed") and len(t) > 5: return t[:-2]
    if t.endswith("es") and len(t) > 5: return t[:-2]
    if t.endswith("s") and not t.endswith("ss"): return t[:-1]
    return t


def tokenize(s: str, do_stem: bool = False) -> list[str]:
    out = []
    for t in _TOK.findall(s):
        t = t.lower(); out.append(stem(t) if do_stem else t)
        if "_" in t:  # model_dump -> also 'model', 'dump'
            out.extend(stem(p) if do_stem else p for p in t.split("_") if p)
    return out


def _blocks(text: str, words: int) -> list[str]:
    """Blank-line blocks; a block over `words` (e.g. a long bullet list) is split at line breaks."""
    out = []
    for p in re.split(r"\n\s*\n", text):
        if len(p.split()) <= words:
            out.append(p); continue
        cur, n = [], 0
        for line in p.split("\n"):
            w = len(line.split())
            if cur and n + w > words:
                out.append("\n".join(cur)); cur, n = [], 0
            cur.append(line); n += w
        if cur: out.append("\n".join(cur))
    return out


_MD_HEAD = re.compile(r"^\s{0,3}#{1,6}\s+(.*\S)\s*$")
_RST_RULE = re.compile(r"^([=\-~^\"'`#*+])\1{2,}\s*$")


def _sections(text: str) -> list[tuple[str, str]]:
    """Split a page into (heading, body lines) at Markdown '#' headings and RST/Django underlined headings.
    The heading line (and its underline) stays in the section body, so every chunk is still a verbatim slice."""
    lines = text.split("\n"); starts = []
    for i, l in enumerate(lines):
        m = _MD_HEAD.match(l)
        if m: starts.append((i, m.group(1)))
        elif i + 1 < len(lines) and l.strip() and not _RST_RULE.match(l) and _RST_RULE.match(lines[i + 1]) and len(lines[i + 1].strip()) >= 3:
            starts.append((i, l.strip()))
    if not starts or starts[0][0] > 0: starts.insert(0, (0, ""))
    out = []
    for (a, h), nxt in zip(starts, starts[1:] + [(len(lines), "")]):
        out.append((h, "\n".join(lines[a:nxt[0]])))
    return out


def chunk_pages(pages: dict[str, str], words: int = CHUNK_WORDS, by_heading: bool = False) -> list[Chunk]:
    if by_heading:
        chunks = []
        for src, text in pages.items():
            i = 0
            for head, body in _sections(text):
                cur, n = [], 0
                for p in _blocks(body, words):
                    w = len(p.split())
                    if cur and n + w > words:
                        chunks.append(Chunk(src, i, "\n\n".join(cur), head)); i += 1; cur, n = [], 0
                    cur.append(p); n += w
                if cur and any(x.strip() for x in cur): chunks.append(Chunk(src, i, "\n\n".join(cur), head)); i += 1
        return chunks
    chunks = []
    for src, text in pages.items():
        cur, n, i = [], 0, 0
        for p in _blocks(text, words):
            w = len(p.split())
            if cur and n + w > words:
                chunks.append(Chunk(src, i, "\n\n".join(cur))); i += 1; cur, n = [], 0
            cur.append(p); n += w
        if cur: chunks.append(Chunk(src, i, "\n\n".join(cur)))
    return chunks


LOW_VALUE_PAGE = re.compile(r"(?i)(^|/)(blog|news|changelog|changes|history|releases?|whats?[-_]?new|upgrade[-_]?notes?)([-_./]|$)")


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75,
                 identifier_boost: float = DEFAULT_IDENTIFIER_BOOST, heading_weight: int = 0, page_prior: float = 1.0,
                 stemming: bool = False, prefix_min: int = 0, source_extra: dict | None = None):
        self.chunks, self.k1, self.b, self.boost, self.stemming = chunks, k1, b, identifier_boost, stemming
        self.prefix_min = prefix_min                 # 0 = off; else a query word also (half-weight) matches document words it is a prefix of, or that are a prefix of it
        self.prior = [page_prior if (page_prior != 1.0 and LOW_VALUE_PAGE.search(c.source)) else 1.0 for c in chunks]
        # the page path is searchable too: 'migration' should favour docs/migration.md; heading_weight repeats the section heading
        self.tf = [Counter(tokenize(c.source + " " + (source_extra or {}).get(c.source, "") + " " + (c.heading + " ") * heading_weight + c.text, stemming)) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if chunks else 0.0
        df = Counter(w for t in self.tf for w in t)
        n = len(chunks)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    def related(self, t: str) -> list[str]:
        """Document words that share a prefix relation with query word t ('async' ~ 'asynchronous', 'auth' ~ 'authentication').
        The shorter word must have >= prefix_min letters and be >= 25% of the longer; at most 8, the rarest first."""
        if not self.prefix_min or not t.isalpha() or len(t) < self.prefix_min: return []
        if not hasattr(self, "_alpha"): self._alpha = [w for w in self.idf if w.isalpha()]
        out = [w for w in self._alpha if w != t and (w.startswith(t) or t.startswith(w))
               and min(len(w), len(t)) >= self.prefix_min and min(len(w), len(t)) / max(len(w), len(t)) >= 0.25]
        return sorted(out, key=lambda w: -self.idf[w])[:8]

    @staticmethod
    def identifiers(query: str) -> list[str]:
        out = []
        for m in _IDENT.finditer(query):
            ident = next(g for g in m.groups() if g).strip().rstrip("()")
            if len(ident) >= 4 and ident not in out: out.append(ident)
        return out

    def search(self, query: str, k: int = 6) -> list[tuple[float, Chunk]]:
        qt = set(tokenize(query, self.stemming))
        q = [t for t in qt if t in self.idf]
        weight = {t: 1.0 for t in q}
        if self.prefix_min:
            for t in qt:
                for w in self.related(t):
                    if w not in weight: weight[w] = 0.5
            q = list(weight)
        idents = self.identifiers(query) if self.boost else []
        scored = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += weight[t] * self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
            if idents:  # exact, case-sensitive occurrence of a name from the question
                text = self.chunks[i].text
                s += self.boost * min(2, sum(1 for x in idents if x in text))
            s *= self.prior[i]
            if s > 0: scored.append((s, self.chunks[i]))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]


_HISTORY = re.compile(r"\b(remov\w*|deprecat\w*|renam\w*|replac\w*|introduc\w*|added in|since (?:which |what )?version|changelog|release notes?|history|when was|which version|what version|"
                      r"what changed|what happened to|chang\w* (?:in|since|between|from)|since\b|\bstill\b|\bbecame\b|\buntil\b|\bas of\b|\b\d+\.\d+(?:\.\d+)?\b|no longer|still (?:available|supported|works?)|latest version|upgrad\w*|migrat\w*|breaking)\b", re.I)


def history_intent(question: str) -> bool:
    """Does the question ask about change over time (removed, deprecated, since which version...)? Then the changelog is searched too."""
    return bool(_HISTORY.search(question))


_CODE_INTENT = re.compile(r"(?i)\b(example|examples|sample|snippet|code|implement\w*|write|build|create|show me|how (?:do|can|should) i|how to|tutorial)\b")


def code_intent(question: str) -> bool:
    """Does the question ask for working code? Then example files (when the library has them) are searched too."""
    return bool(_CODE_INTENT.search(question))
