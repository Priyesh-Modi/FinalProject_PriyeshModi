from pinned_docs.snapshot import content_notes

W = "word " * 100


def test_no_notes_for_ordinary_docs():
    assert content_notes({f"docs/guide{i}.md": W for i in range(10)}) == []


def test_changelog_share_is_flagged():
    pages = {"docs/a.md": W, "docs/changelogs/CHANGELOG_V1.md": W * 5}
    assert "changelog" in content_notes(pages)[0]


def test_contributor_share_is_flagged_and_names_files():
    pages = {"docs/contributing/a.md": W, "docs/contributing/b.md": W, "docs/triage.md": W, "docs/usage.md": W}
    n = content_notes(pages)
    assert any("contributor" in x and "3 of 4" in x for x in n)


def test_empty_is_safe():
    assert content_notes({}) == []
