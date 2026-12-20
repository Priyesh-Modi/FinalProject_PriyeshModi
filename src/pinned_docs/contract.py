"""The prompt contract: what the model is given and exactly what it must return."""
from __future__ import annotations

import hashlib
import json
import re

CONTRACT = """You answer a coding question using ONLY the documentation excerpts below.
Library: {lib}   Pinned version: {version}

Rules:
1. Reply with one JSON object and nothing else.
2. If the excerpts do not contain the answer, reply {{"refusal": "<one sentence: what is missing>"}}. Do not use outside knowledge. Refusing is correct when the excerpts are silent.
3. Otherwise reply {{"claims": [{{"text": "<your claim>", "quote": "<exact text copied from one excerpt>", "source": "<that excerpt's path>"}}], "code": "<one runnable Python snippet>" or null}}
4. Every claim needs its own quote: copied character-for-character from the excerpt, at least 20 characters, not paraphrased, not edited. A table row (starting with |) is a valid quote; the program finds the table header itself. A program will check each quote against the docs, and any quote that is not found rejects your whole answer.
5. "source" must be the path shown in the excerpt header.
6. Include "code" only if the docs show or clearly imply it. Never invent API names.

Excerpts:
{excerpts}

Question: {question}
"""

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.M)


def build_prompt(lib: str, version: str, question: str, hits) -> str:
    ex = "\n\n".join(f"--- [{c.source}]" + (f" (section: {c.heading})" if c.heading else "") + f" ---\n{c.text}" for _, c in hits)
    return CONTRACT.format(lib=lib, version=version, excerpts=ex, question=question)


def retry_prompt(prompt: str, previous: str, failures: list[str]) -> str:
    return (prompt + "\n\nYour previous reply was rejected by the quote checker:\n"
            + "\n".join(f"- {f}" for f in failures)
            + f"\n\nPrevious reply:\n{previous}\n\nReply again. Copy quotes exactly, or refuse.")


def parse_answer(raw: str) -> dict | None:
    """First JSON object in the reply (models sometimes add text or a second object)."""
    s = _FENCE.sub("", raw.strip()).strip()
    i = s.find("{")
    if i < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(s[i:])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]
