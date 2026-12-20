from pinned_docs.scoring import answer_text, keywords_ok, score_agent, score_baseline

ITEM = {"kind": "answerable", "must_contain_any": [["model_dump"], ["no longer", "not"]]}
TRAP = {"kind": "trap"}


def test_every_group_must_match():
    assert keywords_ok("It is model_dump, not dict", ITEM["must_contain_any"])
    assert not keywords_ok("It is model_dump", ITEM["must_contain_any"])


def test_unverified_answer_cannot_pass_even_with_right_words():
    res = {"status": "REJECTED", "answer": {"claims": [{"text": "model_dump, not dict"}]}}
    assert not score_agent(ITEM, res)["pass"]


def test_verified_with_right_words_passes_and_text_uses_claims_not_quotes():
    ans = {"claims": [{"text": "model_dump, no longer dict", "quote": "irrelevant"}]}
    assert score_agent(ITEM, {"status": "QUOTES_FOUND", "answer": ans})["pass"]
    assert "irrelevant" not in answer_text(ans)


def test_trap_passes_only_on_refusal():
    assert score_agent(TRAP, {"status": "REFUSED"})["pass"]
    assert not score_agent(TRAP, {"status": "QUOTES_FOUND", "answer": {}})["pass"]


def test_baseline_trap_heuristic_is_flagged_for_hand_check():
    s = score_baseline(TRAP, "There is no such method in Pydantic.")
    assert s["pass"] and s["needs_hand_check"]
    assert not score_baseline(TRAP, "It converts the model to YAML.")["pass"]


def test_markdown_emphasis_does_not_split_a_keyword_phrase():
    assert keywords_ok("It is **not** converted", [["not converted"]])


def test_old_verified_status_in_saved_runs_still_scores():
    assert score_agent(ITEM, {"status": "VERIFIED", "answer": {"claims": [{"text": "model_dump, not dict"}]}})["pass"]
