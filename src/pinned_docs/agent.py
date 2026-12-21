"""ask(): retrieve -> prompt -> model -> parse -> quote-check -> (one retry) -> verdict.

Status values:
  QUOTES_FOUND  every claim's quote was found verbatim on the cited page. This does NOT mean
                each claim is supported by its quote (measured: about half of such answers on
                Flask had at least one claim its quote did not fully back); see `warnings`
                on each claim and the README. Earlier saved runs call this status VERIFIED.
  REFUSED    the model said the docs don't cover it (a refusal is not itself verified:
             nothing checks that the docs really are silent). With refusal_retry_k set, a refusal is
             retried ONCE with more passages before it is reported; if that second pass produces quotes
             the status is QUOTES_FOUND and the record says `answered_on_second_pass`.
  REJECTED   the model's answer failed the checks twice; its claims are NOT shown as an answer
  NO_CONTEXT retrieval found nothing; the model is not called
  ERROR      the model could not be run
"""
from __future__ import annotations

from .coverage import parse_not_covered, split_parts, unaddressed_sentences
from .contract import build_prompt, parse_answer, retry_prompt, sha
from .models import ModelError
from .quotes import check_answer
from .retrieval import BM25, chunk_pages, code_intent, history_intent, tokenize


class Agent:
    def __init__(self, lib: str, version: str, pages: dict, model, k: int = 6, refusal_retry_k: int = 0,
                 history_pages: dict | None = None, coverage: bool = False, example_pages: dict | None = None, example_context: dict | None = None, per_part: bool = False):
        self.example_pages = example_pages or {}      # example files the docs include from outside the docs folder: a SEPARATE index, searched only for code questions
        self.per_part = per_part                     # multi-part question: retrieve for each part separately and fill the k slots from all parts
        self.coverage = coverage                     # ask the model to list question parts the excerpts do not answer
        self.lib, self.version, self.model, self.k = lib, version, model, k
        self.refusal_retry_k = refusal_retry_k       # 0 = off
        self.docs_pages = pages
        self.history_pages = history_pages or {}     # root-level changelogs: a SEPARATE index, searched only for history-type questions
        self.pages = {**pages, **self.history_pages, **self.example_pages}  # what a quote may be verified against
        self.index = BM25(chunk_pages(pages))
        self.example_index = BM25(chunk_pages(self.example_pages), source_extra=example_context) if self.example_pages else None
        self.history_index = BM25(chunk_pages(self.history_pages, by_heading=True)) if self.history_pages else None

    def ask(self, question: str) -> dict:
        first = self._ask_with(question, self.k)
        if first["status"] != "REFUSED" or self.refusal_retry_k <= self.k or sum(1 for r in first["retrieved"] if not r.get("history") and not r.get("example")) < self.k:
            return first        # not refused, retry off, or retrieval already returned everything it had
        second = self.second_pass(question)
        if second["status"] == "QUOTES_FOUND":
            return {**second, "answered_on_second_pass": True,
                    "first_pass": {"k": self.k, "status": "REFUSED", "refusal": (first.get("answer") or {}).get("refusal"),
                                   "retrieved": first["retrieved"], "attempts": first["attempts"]}}
        return {**first, "second_pass": {"k": self.refusal_retry_k, "status": second["status"]}}

    def second_pass(self, question: str) -> dict:
        """The same pipeline with refusal_retry_k passages. Public so an evaluation can run it on refusals only."""
        if self.refusal_retry_k <= self.k:
            raise ValueError(f"second_pass needs refusal_retry_k > k (got {self.refusal_retry_k} and {self.k}); a silent empty retrieval would look like a result")
        return self._ask_with(question, self.refusal_retry_k)

    def _search(self, question: str, k: int) -> list:
        full = self.index.search(question, k)
        parts = split_parts(question) if self.per_part else [question]
        if len(parts) < 2: return full
        per = max(1, k // len(parts)); chosen, seen = [], set()
        for ps in zip(*[self.index.search(p, k) for p in parts]):          # round-robin over the parts, best first
            for h in ps:
                key = (h[1].source, h[1].index)
                if key not in seen and len(chosen) < k: seen.add(key); chosen.append(h)
        for h in full:                                                        # leftover slots: the whole-question ranking
            key = (h[1].source, h[1].index)
            if key not in seen and len(chosen) < k: seen.add(key); chosen.append(h)
        return chosen

    def _ask_with(self, question: str, k: int) -> dict:
        if sum(len(t) >= 2 for t in tokenize(question)) < 2:   # "x", "?!", "" carry no question
            return {"question": question, "lib": self.lib, "version": self.version, "retrieved": [], "attempts": [],
                    "status": "NO_CONTEXT", "reason": "question has fewer than 2 word tokens; model not called"}
        hits = self._search(question, k)
        n_docs = len(hits)
        if self.history_index is not None and history_intent(question):
            hits = hits + self.history_index.search(question, max(3, k // 2))
        n_hist = len(hits) - n_docs
        if self.example_index is not None and code_intent(question):
            ex = self.example_index.search(question, 3); hits = hits + ex; n_ex = len(ex)
        else: n_ex = 0
        rec = {"question": question, "lib": self.lib, "version": self.version,
               "retrieved": [{"source": c.source, "chunk": c.index, "score": round(s, 3), **({"history": True} if n_docs <= i < n_docs + n_hist else {}), **({"example": True} if i >= len(hits) - n_ex and n_ex else {})}
                             for i, (s, c) in enumerate(hits)],
               "attempts": []}
        if n_hist: rec["history_passages"] = n_hist
        if n_ex: rec["example_passages"] = n_ex
        if not hits:
            return {**rec, "status": "NO_CONTEXT"}
        prompt = build_prompt(self.lib, self.version, question, hits, coverage=self.coverage)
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
                out = {**rec, "status": "REFUSED" if ans.get("refusal") else "QUOTES_FOUND", "answer": ans}
                if self.coverage and out["status"] == "QUOTES_FOUND":
                    out["not_covered"] = parse_not_covered(ans)
                    out["unaddressed_sentences"] = unaddressed_sentences(question, ans)
                return out
            prompt = retry_prompt(prompt, raw, a["failures"])
        return {**rec, "status": "REJECTED"}
