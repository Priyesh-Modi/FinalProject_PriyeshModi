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


def tokenize(s: str) -> list[str]:
    out = []
    for t in _TOK.findall(s):
        t = t.lower(); out.append(t)
        if "_" in t:  # model_dump -> also 'model', 'dump'
            out.extend(p for p in t.split("_") if p)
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


def chunk_pages(pages: dict[str, str], words: int = CHUNK_WORDS) -> list[Chunk]:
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


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75,
                 identifier_boost: float = DEFAULT_IDENTIFIER_BOOST):
        self.chunks, self.k1, self.b, self.boost = chunks, k1, b, identifier_boost
        # the page path is searchable too: 'migration' should favour docs/migration.md
        self.tf = [Counter(tokenize(c.source + " " + c.text)) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if chunks else 0.0
        df = Counter(w for t in self.tf for w in t)
        n = len(chunks)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    @staticmethod
    def identifiers(query: str) -> list[str]:
        out = []
        for m in _IDENT.finditer(query):
            ident = next(g for g in m.groups() if g).strip().rstrip("()")
            if len(ident) >= 4 and ident not in out: out.append(ident)
        return out

    def search(self, query: str, k: int = 6) -> list[tuple[float, Chunk]]:
        q = [t for t in set(tokenize(query)) if t in self.idf]
        idents = self.identifiers(query) if self.boost else []
        scored = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
            if idents:  # exact, case-sensitive occurrence of a name from the question
                text = self.chunks[i].text
                s += self.boost * min(2, sum(1 for x in idents if x in text))
            if s > 0: scored.append((s, self.chunks[i]))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]
