import json
from pathlib import Path

from pinned_docs.agent import Agent
from pinned_docs.contract import parse_answer
from pinned_docs.models import ModelError
from pinned_docs.retrieval import BM25, chunk_pages
from pinned_docs.snapshot import load_snapshot

PAGES = load_snapshot(Path(__file__).parent / "fixtures")
GOOD = {"claims": [{"text": "Use model_dump.", "quote": "Use `model_dump()` instead of the old name.",
                    "source": "docs/migration.md"}], "code": None}
FAKE = {"claims": [{"text": "Invented.", "quote": "Call .to_dict() which was added in v2.9 for speed.",
                    "source": "docs/migration.md"}], "code": None}


class Script:
    """A fake model that replays a list of replies and records the prompts it was given."""
    def __init__(self, *replies): self.replies, self.prompts = list(replies), []
    def __call__(self, prompt):
        self.prompts.append(prompt)
        r = self.replies.pop(0)
        if isinstance(r, Exception): raise r
        return r if isinstance(r, str) else json.dumps(r)


def agent(model): return Agent("fixture", "0.0", PAGES, model, k=3)


def test_retrieval_puts_the_relevant_page_first():
    top = BM25(chunk_pages(PAGES)).search("what replaced dict() model_dump migration", 3)[0][1]
    assert top.source == "docs/migration.md"


def test_chunks_are_verbatim_slices_of_pages():
    for c in chunk_pages(PAGES):
        assert c.text in PAGES[c.source]


def test_verified_answer():
    r = agent(Script(GOOD)).ask("what replaced dict()?")
    assert r["status"] == "QUOTES_FOUND" and len(r["attempts"]) == 1


def test_fenced_json_is_parsed():
    assert parse_answer("```json\n" + json.dumps(GOOD) + "\n```") == GOOD


def test_refusal_is_reported_as_refused_not_verified():
    r = agent(Script({"refusal": "Docs do not cover this."})).ask("what replaced dict()?")
    assert r["status"] == "REFUSED"


def test_fabricated_quote_then_corrected_on_retry():
    m = Script(FAKE, GOOD); r = agent(m).ask("what replaced dict()?")
    assert r["status"] == "QUOTES_FOUND" and len(r["attempts"]) == 2
    assert "NOT_FOUND" in m.prompts[1]          # the checker's verdict was fed back


def test_fabricated_quote_twice_is_rejected_and_not_presented_as_an_answer():
    r = agent(Script(FAKE, FAKE)).ask("what replaced dict()?")
    assert r["status"] == "REJECTED" and "answer" not in r


def test_right_text_wrong_citation_is_rejected():
    wrong = {"claims": [{"text": "x", "quote": "Validators run after the field has been parsed",
                         "source": "docs/migration.md"}]}
    assert agent(Script(wrong, wrong)).ask("validators dict model_dump").get("status") == "REJECTED"


def test_non_json_reply_is_rejected():
    assert agent(Script("sure! use model_dump", "still not json")).ask("dict model_dump")["status"] == "REJECTED"


def test_no_context_does_not_call_the_model():
    m = Script(); r = agent(m).ask("zzzz qqqq"); assert r["status"] == "NO_CONTEXT" and m.prompts == []


def test_model_failure_is_an_error_not_an_answer():
    assert agent(Script(ModelError("boom"))).ask("dict model_dump")["status"] == "ERROR"


def test_reply_with_two_json_objects_uses_the_first():
    assert parse_answer(json.dumps(GOOD) + "\n\nAlso: " + json.dumps(FAKE)) == GOOD


def test_long_block_without_blank_lines_is_split_and_stays_verbatim():
    page = "# Removed\n\n" + "\n".join(f"* `pkg.Name{i}` was removed in this release" for i in range(200))
    cs = chunk_pages({"d.md": page}, words=50)
    assert len(cs) > 5 and max(len(c.text.split()) for c in cs) <= 60
    norm = " ".join(page.split())
    assert all(" ".join(c.text.split()) in norm for c in cs)


def test_quote_laundering_is_flagged_but_not_rejected():
    """Break attempt 4: fabricated quote rejected, retry keeps the false claim with a real unrelated quote."""
    pages = {"docs/p.md": "Wrap validators are generally slower than other validators in this library."}
    fake = {"claims": [{"text": "Pydantic can validate models on a GPU for speed.", "quote": "GPU validation is enabled by the device key.", "source": "docs/p.md"}]}
    laundered = {"claims": [{"text": "Pydantic can validate models on a GPU for speed.", "quote": "Wrap validators are generally slower than other validators", "source": "docs/p.md"}]}
    r = Agent("x", "1", pages, Script(fake, laundered), k=3).ask("validators gpu speed")
    assert r["status"] == "QUOTES_FOUND"                       # KNOWN GAP: still passes
    assert any("few content words" in w for w in r["attempts"][-1]["check"]["claims"][0]["warnings"])


def test_content_free_questions_never_reach_the_model():
    for q in ("", "   ", "x", "?!?!", "\U0001F600"):
        m = Script(); r = agent(m).ask(q)
        assert r["status"] == "NO_CONTEXT" and m.prompts == [], q
