from pinned_docs.anchors import anchors, unanchored


def test_anchor_kinds_are_found():
    a = anchors("Use `Field` with model_dump_json() and TypeAdapter in v2.8 via pydantic.types.FailFast")
    for x in ("Field", "model_dump_json", "TypeAdapter", "2.8", "pydantic.types.FailFast"):
        assert x in a


def test_supported_claim_has_no_missing_anchor():
    q = "In V2 the `dict()` method was renamed to model_dump()"
    assert unanchored("model_dump() replaced dict()", q) == []


def test_claim_naming_something_absent_from_its_quote_is_flagged():
    q = "Pydantic will defer building the core schema until the first time it is needed"
    assert unanchored("If defer_build is set to True, building is deferred", q) == ["defer_build"]


def test_version_number_must_appear_in_quote():
    assert unanchored("Available since v2.8", "Starting in v2.8+, you can apply") == []
    assert unanchored("Available since 2.9", "Starting in v2.8+, you can apply") == ["2.9"]


def test_plain_prose_has_no_anchors_so_nothing_is_flagged():
    assert unanchored("It is slower because of extra work", "anything at all") == []


def test_dotted_name_needs_every_part():
    assert unanchored("moved to pydantic.alias_generators.to_pascal",
                      "[`pydantic.alias_generators.to_pascal`]") == []
    assert unanchored("moved to pydantic.alias_generators.to_pascal", "to_camel") != []


def test_e_g_is_not_an_anchor():
    assert anchors("annotate the type, e.g. list[int]") == []


def test_truncated_quote_detection():
    from pinned_docs.anchors import truncated
    assert truncated("by setting the `strict` parameter of the")
    assert truncated("moved to a separate package,")
    assert not truncated("Wrap validators are generally slower than other validators.")
    assert not truncated("| `dict()` | `model_dump()` |")


def test_unrelated_real_quote_is_flagged_as_low_overlap():
    from pinned_docs.anchors import overlap
    assert overlap("Pydantic can validate models on a GPU for speed.", "Wrap validators are generally slower than other validators.") == 0.0
    assert overlap("Wrap validators are slower than other validators.", "Wrap validators are generally slower than other validators.") == 1.0


def test_low_overlap_warning_reaches_the_report_and_does_not_fail_the_answer():
    from pinned_docs.quotes import check_answer
    pages = {"d.md": "Wrap validators are generally slower than other validators in this library."}
    ans = {"claims": [{"text": "Pydantic can validate models on a GPU for speed.",
                       "quote": "Wrap validators are generally slower than other validators", "source": "d.md"}]}
    rep = check_answer(ans, pages)
    assert rep["ok"] and any("few content words" in w for w in rep["claims"][0]["warnings"])
