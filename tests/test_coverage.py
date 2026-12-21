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


def test_prefix_matching_finds_abbreviations_both_ways():
    from pinned_docs.retrieval import BM25
    chunks = [Chunk("a.md", 0, "Use asynchronous code and authentication for the environment."), Chunk("b.md", 0, "Nothing relevant here about colours.")]
    off, on = BM25(chunks), BM25(chunks, prefix_min=3)
    assert off.search("async auth env") == []
    assert on.search("async auth env")[0][1].source == "a.md"
    assert BM25([Chunk("c.md", 0, "the async loop and auth")], prefix_min=3).search("asynchronous authentication")[0][1].source == "c.md"
    assert on.related("cat") == []          # no prefix relation, nothing added


def test_split_parts():
    from pinned_docs.coverage import split_parts
    assert len(split_parts("How do I add a blueprint? Also how do I read the session?")) == 2
    assert len(split_parts("How do I skip a test conditionally, and how do I capture log output in a test?")) == 2
    q = "How do I add a blueprint to the app and register it?"
    assert split_parts(q) == [q]
    assert split_parts("What is X?") == ["What is X?"]


def test_per_part_search_mixes_both_parts_and_is_a_noop_for_one_part():
    from pinned_docs.agent import Agent
    pages = {f"a{i}.md": "Blueprints register routes with the app. blueprint blueprint " * 3 for i in range(8)}
    pages["s.md"] = "The session stores data between requests in a signed cookie."
    q = "How do I register a blueprint? Also how do I use the session cookie?"
    base = Agent("l", "1", pages, None, k=3); pp = Agent("l", "1", pages, None, k=3, per_part=True)
    assert "s.md" in [c.source for _, c in pp._search(q, 3)]
    one = "How do I register a blueprint with the app"
    assert [c.source for _, c in base._search(one, 3)] == [c.source for _, c in pp._search(one, 3)]


def test_library_under_test_may_be_imported_only_with_the_sandbox():
    from pinned_docs.coderun import unsafe_reason
    code = "import requests\nprint(1)"
    assert unsafe_reason(code) == "imports requests"
    assert unsafe_reason(code, frozenset({"requests"})) is None
    assert unsafe_reason("import socket", frozenset({"requests"})) == "imports socket"      # others stay denied
    assert unsafe_reason("from httpx import Client", frozenset({"httpx"})) is None


def test_pip_version_from_tags():
    from pinned_docs.coderun import pip_spec, pip_version
    assert pip_version("v2.14.1") == "2.14.1" and pip_version("rel_2_1_10") == "2.1.10" and pip_version("3.1.3") == "3.1.3"
    assert pip_spec({"pip": "sqlalchemy", "tag": "rel_2_1_10"}) == "sqlalchemy==2.1.10"
    assert pip_spec({"tag": "1.0"}) is None


def test_status_line_does_not_claim_an_unsafe_snippet_ran():
    from pinned_docs.cli import code_status_line
    line = code_status_line({"status": "CODE_UNSAFE", "detail": "not run: imports socket"})
    assert "NOT executed" in line and "ran against" not in line


def test_blind_check_derives_answer_level_label():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("blind_check", pathlib.Path(__file__).resolve().parents[1] / "scripts/blind_check.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.derive(["Y", "Y"]) == "SUPPORTED" and m.derive(["Y", "P"]) == "WEAK" and m.derive(["P", "N"]) == "UNSUPPORTED"
    assert m.derive(["?", "-"]) is None
