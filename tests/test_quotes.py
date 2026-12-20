from pathlib import Path

import pytest

from pinned_docs.quotes import check_answer, check_quote, normalize
from pinned_docs.snapshot import SnapshotError, load_snapshot, manifest

FIX = Path(__file__).parent / "fixtures"
PAGES = load_snapshot(FIX)
MIG = "docs/migration.md"


def test_verbatim_quote_passes():
    r = check_quote("Use `model_dump()` instead of the old name.", MIG, PAGES)
    assert r.ok and r.reason == "PASS"


def test_whitespace_differences_are_tolerated():
    r = check_quote("The `dict()` method   was\nrenamed.", MIG, PAGES)
    assert r.ok


@pytest.mark.parametrize("quote,reason", [
    ("Use `model_dump()` instead of the previous name.", "NOT_FOUND"),   # one word swapped
    ("Use `model_dump()` instead of the old name", "PASS"),              # dropped period: still verbatim
    ("USE `model_dump()` instead of the old name.", "NOT_FOUND"),        # case change is not verbatim
    ("", "EMPTY"),
    ("old name.", "TOO_SHORT"),
])
def test_quote_cases(quote, reason):
    assert check_quote(quote, MIG, PAGES).reason == reason


def test_real_text_with_wrong_citation_fails():
    r = check_quote("Validators run after the field has been parsed", MIG, PAGES)
    assert not r.ok and r.reason == "FOUND_ELSEWHERE" and r.detail == "docs/other.md"


def test_missing_source_fails():
    assert check_quote("Use `model_dump()` instead of", "docs/nope.md", PAGES).reason == "SOURCE_MISSING"


def test_refusal_passes_without_claims():
    assert check_answer({"refusal": "The docs do not cover this."}, PAGES)["ok"]


def test_empty_answer_fails():
    assert not check_answer({}, PAGES)["ok"]


def test_one_bad_claim_fails_the_answer():
    ans = {"claims": [
        {"text": "a", "quote": "Use `model_dump()` instead of the old name.", "source": MIG},
        {"text": "b", "quote": "This sentence is invented by the model.", "source": MIG},
    ]}
    rep = check_answer(ans, PAGES)
    assert not rep["ok"] and [c["ok"] for c in rep["claims"]] == [True, False]


def test_manifest_counts_come_from_files():
    m = manifest(FIX)
    assert m["pages"] == 4 and m["words"] == sum(len(t.split()) for t in PAGES.values())
    assert manifest(FIX)["content_sha256"] == m["content_sha256"]


def test_missing_docs_dir_is_an_error(tmp_path):
    with pytest.raises(SnapshotError):
        load_snapshot(tmp_path)


def test_normalize():
    assert normalize("  a \n b\t") == "a b"


def test_rst_pages_are_loaded_and_wrapped_lines_match():
    assert "docs/guide.rst" in PAGES
    r = check_quote("never opens a socket until the first request.", "docs/guide.rst", PAGES)
    assert r.ok


def test_short_command_is_accepted_when_long_enough_and_real():
    pages = {"d.md": "Run: pip install bump-pydantic and then bump-pydantic my_package."}
    assert check_quote("pip install bump-pydantic", "d.md", pages).ok
    assert check_quote("bump-pydantic my_package", "d.md", pages).ok


def test_punctuation_does_not_count_as_words():
    pages = {"d.md": "x | | | | y"}
    assert check_quote("| | | |", "d.md", pages).reason == "TOO_SHORT"


TBL = "docs/table.md"


def test_table_row_passes_and_returns_the_header_found_by_code():
    r = check_quote("| `dict()` | `model_dump()` |", TBL, PAGES)
    assert r.ok and r.context == "| Old name | New name |"


def test_row_like_line_outside_a_table_is_rejected():
    assert check_quote("| `orphan()` | `row()` |", TBL, PAGES).reason == "TABLE_NO_HEADER"


def test_header_context_reaches_the_answer_report():
    ans = {"claims": [{"text": "t", "quote": "| `copy()` | `model_copy()` |", "source": TBL}]}
    assert check_answer(ans, PAGES)["claims"][0]["context"] == "| Old name | New name |"


def test_warnings_flag_unsupported_name_and_truncation_but_do_not_fail_the_answer():
    ans = {"claims": [
        {"text": "If defer_build is set, it is deferred.", "quote": "Use `model_dump()` instead of the old name.", "source": MIG},
        {"text": "x", "quote": "The `dict()` method was renamed.  Use `model_dump()` instead of", "source": MIG}]}
    rep = check_answer(ans, PAGES)
    assert rep["ok"]
    assert any("defer_build" in w for w in rep["claims"][0]["warnings"])
    assert "quote ends mid-sentence" in rep["claims"][1]["warnings"]


def test_autodoc_share_counts_sphinx_and_mkdocstrings_but_not_vitepress_containers():
    from pinned_docs.snapshot import autodoc_share
    pages = {"a.rst": ".. autofunction:: secure_filename\n", "b.md": "::: pydantic.main.BaseModel\n", "c.md": "::: tip\nhello\n:::\n", "d.md": "plain"}
    assert autodoc_share(pages) == {"pages_with_autodoc": 2, "pages": 4, "share": 0.5}
