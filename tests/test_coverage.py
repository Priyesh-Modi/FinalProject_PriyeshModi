from pinned_docs.contract import build_prompt
from pinned_docs.coverage import parse_not_covered, unaddressed_sentences
from pinned_docs.retrieval import Chunk


def _hits():
    return [(1.0, Chunk("a.md", 0, "Some text about retries in the docs."))]


def test_prompt_unchanged_when_coverage_off():
    h = _hits()
    assert "not_covered" not in build_prompt("l", "1", "q q", h)
    assert build_prompt("l", "1", "q q", h) == build_prompt("l", "1", "q q", h, coverage=False)


def test_prompt_has_rule_when_on():
    p = build_prompt("l", "1", "q q", _hits(), coverage=True)
    assert 'not_covered' in p and p.index("not_covered") < p.index("Excerpts:")


def test_parse_not_covered_validates():
    assert parse_not_covered({"not_covered": ["timeouts", "", 3, " code "]}) == ["timeouts", "code"]
    assert parse_not_covered({"not_covered": "timeouts"}) == []
    assert parse_not_covered({}) == []
    assert len(parse_not_covered({"not_covered": ["x" * 500]})[0]) == 120
    assert len(parse_not_covered({"not_covered": ["a"] * 20})) == 8


def test_unaddressed_sentences():
    ans = {"claims": [{"text": "Retry adapters mount on a session", "quote": "mount an HTTPAdapter with Retry"}], "code": None}
    q = "How do I configure retries with a session? Also show how to set request timeouts per call."
    assert unaddressed_sentences(q, ans) == ["Also show how to set request timeouts per call."]
    assert unaddressed_sentences("How do I configure retries with a session?", ans) == []
