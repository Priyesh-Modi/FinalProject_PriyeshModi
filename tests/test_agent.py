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


def test_refusal_retry_off_by_default_so_a_refusal_stays_a_refusal():
    m = Script({"refusal": "not covered"}); r = agent(m).ask("what replaced dict model_dump")
    assert r["status"] == "REFUSED" and len(m.prompts) == 1


def _many_pages():
    return {f"docs/p{i}.md": f"# Page {i}\n\nThe widget number {i} supports the gadget option {i}. Use model_dump to export widget {i}.\n" for i in range(30)}


def test_refusal_is_retried_once_with_more_passages_and_the_second_answer_is_used():
    good = {"claims": [{"text": "widget 3 supports gadget option 3", "quote": "The widget number 3 supports the gadget option 3.", "source": "docs/p3.md"}]}
    m = Script({"refusal": "not covered"}, good)
    r = Agent("x", "1", _many_pages(), m, k=2, refusal_retry_k=10).ask("which widget supports the gadget option")
    assert r["status"] == "QUOTES_FOUND" and r["answered_on_second_pass"] and r["first_pass"]["status"] == "REFUSED"
    assert len(m.prompts) == 2 and m.prompts[1].count("--- [") > m.prompts[0].count("--- [")      # the second prompt really had more passages


def test_a_second_refusal_is_final_and_a_second_pass_cannot_bypass_the_quote_check():
    fake = {"claims": [{"text": "x", "quote": "This sentence is invented by the model entirely.", "source": "docs/p3.md"}]}
    m = Script({"refusal": "no"}, fake, fake)
    r = Agent("x", "1", _many_pages(), m, k=2, refusal_retry_k=10).ask("which widget supports the gadget option")
    assert r["status"] == "REFUSED" and r["second_pass"]["status"] == "REJECTED"      # fabricated quote on the second pass is still rejected


def test_no_retry_when_retrieval_already_returned_everything():
    m = Script({"refusal": "no"}); r = Agent("x", "1", {"docs/a.md": "widget gadget option text here for testing purposes"}, m, k=6, refusal_retry_k=20).ask("widget gadget option")
    assert r["status"] == "REFUSED" and len(m.prompts) == 1


def test_second_pass_refuses_to_run_with_retry_off_instead_of_silently_finding_nothing():
    import pytest
    with pytest.raises(ValueError, match="refusal_retry_k"):
        agent(Script()).second_pass("anything at all here")


def test_cli_note_says_what_the_retry_did_when_it_did_not_help():
    from pinned_docs.cli import second_pass_note
    assert second_pass_note({"status": "REFUSED"}) == ""
    assert "also refused" in second_pass_note({"second_pass": {"k": 20, "status": "REFUSED"}})
    assert "could not be verified" in second_pass_note({"second_pass": {"k": 20, "status": "REJECTED"}})


# ---- changelog (history) passages -------------------------------------------------------------------------------
CHANGELOG = ("Changes\n=======\n\nVersion 3.0.0\n-------------\n\n- The `before_first_request` decorator was removed.  Use the application factory instead.\n\n"
             "Version 2.2.0\n-------------\n\n- The `before_first_request` decorator is deprecated and will be removed in 3.0. " + "Padding sentence for length. " * 20 + "\n")


def test_load_changelogs_keeps_real_files_and_skips_stubs_and_other_files(tmp_path):
    from pinned_docs.snapshot import load_changelogs
    (tmp_path / "CHANGES.rst").write_text(CHANGELOG); (tmp_path / "CHANGELOG.md").write_text("see the website")
    (tmp_path / "README.md").write_text(CHANGELOG); (tmp_path / "docs").mkdir(); (tmp_path / "docs" / "HISTORY.md").write_text(CHANGELOG)
    assert list(load_changelogs(tmp_path)) == ["CHANGES.rst"]


def test_history_intent_detects_questions_about_change_over_time():
    from pinned_docs.retrieval import history_intent
    for q in ("When was before_first_request removed?", "Is X still available in the latest version?", "What replaced dict() in v2?",
              "Which version deprecated sparse?", "Has the API changed since 1.4?", "What is the migration path?",
              "What happened to the proxies argument in HTTPX 0.28?", "Does Pydantic still emit a warning?", "Which names became private, and until which version do the old ones work?"):
        assert history_intent(q), q
    for q in ("How do I set a cookie?", "What does the TESTING config do?", "Which method returns a list?"):
        assert not history_intent(q), q


def test_history_question_also_searches_the_changelog_and_shows_the_section_title():
    docs = {"docs/a.md": "Application factories create the app. Use create_app to build the app object for your project."}
    good = {"claims": [{"text": "It was removed in 3.0.0.", "quote": "The `before_first_request` decorator was removed.", "source": "CHANGES.rst"}]}
    m = Script(good)
    r = Agent("flask", "3", docs, m, k=3, history_pages={"CHANGES.rst": CHANGELOG}).ask("When was before_first_request removed?")
    assert r["status"] == "QUOTES_FOUND" and r["history_passages"] >= 1                        # a quote from the changelog page verifies
    assert "(section: Version 3.0.0)" in m.prompts[0] and any(x.get("history") for x in r["retrieved"])


def test_a_non_history_question_does_not_pull_in_the_changelog():
    docs = {"docs/a.md": "Application factories create the app. Use create_app to build the app object for your project."}
    m = Script({"refusal": "no"})
    r = Agent("flask", "3", docs, m, k=3, history_pages={"CHANGES.rst": CHANGELOG}).ask("How do application factories create the app object?")
    assert "history_passages" not in r and "CHANGES.rst" not in m.prompts[0]


def test_without_history_pages_behaviour_is_unchanged_and_a_changelog_quote_is_rejected():
    docs = {"docs/a.md": "Application factories create the app. Use create_app to build the app object for your project."}
    fake = {"claims": [{"text": "x", "quote": "The `before_first_request` decorator was removed.", "source": "CHANGES.rst"}]}
    r = Agent("flask", "3", docs, Script(fake, fake), k=3).ask("When was before_first_request removed from the app factories?")
    assert r["status"] == "REJECTED"           # CHANGES.rst is not a known page, so the quote cannot be verified
