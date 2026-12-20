"""ask(): retrieve -> prompt -> model -> parse -> quote-check -> (one retry) -> verdict.

Status values:
  QUOTES_FOUND  every claim's quote was found verbatim on the cited page. This does NOT mean
                each claim is supported by its quote (measured: about half of such answers on
                Flask had at least one claim its quote did not fully back); see `warnings`
                on each claim and the README. Earlier saved runs call this status VERIFIED.
  REFUSED    the model said the docs don't cover it (a refusal is not itself verified:
             nothing checks that the docs really are silent)
  REJECTED   the model's answer failed the checks twice; its claims are NOT shown as an answer
  NO_CONTEXT retrieval found nothing; the model is not called
  ERROR      the model could not be run
"""
from __future__ import annotations

from .contract import build_prompt, parse_answer, retry_prompt, sha
from .models import ModelError
from .quotes import check_answer
from .retrieval import BM25, chunk_pages, tokenize


class Agent:
    def __init__(self, lib: str, version: str, pages: dict, model, k: int = 6):
        self.lib, self.version, self.pages, self.model, self.k = lib, version, pages, model, k
        self.index = BM25(chunk_pages(pages))

    def ask(self, question: str) -> dict:
        if sum(len(t) >= 2 for t in tokenize(question)) < 2:   # "x", "?!", "" carry no question
            return {"question": question, "lib": self.lib, "version": self.version, "retrieved": [], "attempts": [],
                    "status": "NO_CONTEXT", "reason": "question has fewer than 2 word tokens; model not called"}
        hits = self.index.search(question, self.k)
        rec = {"question": question, "lib": self.lib, "version": self.version,
               "retrieved": [{"source": c.source, "chunk": c.index, "score": round(s, 3)} for s, c in hits],
               "attempts": []}
        if not hits:
            return {**rec, "status": "NO_CONTEXT"}
        prompt = build_prompt(self.lib, self.version, question, hits)
        for attempt in range(2):
            try:
                raw = self.model(prompt)
            except ModelError as e:
                return {**rec, "status": "ERROR", "error": str(e)}
            ans = parse_answer(raw)
            a = {"prompt_sha": sha(prompt), "raw": raw}
            if ans is None:
                a["failures"] = ["reply was not a JSON object"]
            else:
                rep = check_answer(ans, self.pages); a["check"] = rep
                a["failures"] = [f"claim {i+1}: quote {c['reason']} {c['detail']}".strip()
                                 for i, c in enumerate(rep["claims"]) if not c["ok"]] or \
                                ([rep["error"]] if rep.get("error") else [])
            rec["attempts"].append(a)
            if ans is not None and not a["failures"]:
                return {**rec, "status": "REFUSED" if ans.get("refusal") else "QUOTES_FOUND", "answer": ans}
            prompt = retry_prompt(prompt, raw, a["failures"])
        return {**rec, "status": "REJECTED"}
