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


def chunk_pages(pages: dict[str, str], words: int = CHUNK_WORDS) -> list[Chunk]:
    chunks = []
    for src, text in pages.items():
        paras = re.split(r"\n\s*\n", text)
        cur, n, i = [], 0, 0
        for p in paras:
            w = len(p.split())
            if cur and n + w > words:
                chunks.append(Chunk(src, i, "\n\n".join(cur))); i += 1; cur, n = [], 0
            cur.append(p); n += w
        if cur: chunks.append(Chunk(src, i, "\n\n".join(cur)))
    return chunks


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        # the page path is searchable too: 'migration' should favour docs/migration.md
        self.tf = [Counter(tokenize(c.source + " " + c.text)) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if chunks else 0.0
        df = Counter(w for t in self.tf for w in t)
        n = len(chunks)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    def search(self, query: str, k: int = 6) -> list[tuple[float, Chunk]]:
        q = [t for t in set(tokenize(query)) if t in self.idf]
        scored = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
            if s > 0: scored.append((s, self.chunks[i]))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]
