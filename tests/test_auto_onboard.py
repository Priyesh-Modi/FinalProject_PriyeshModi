import pytest
from test_onboard import make_repo, pages, root_of

from pinned_docs.onboard import OnboardError, auto_onboard, looks_like_repo, tag_for_version


def repo_with_two_releases(tmp_path):
    return make_repo(tmp_path, pages("docs", 8), tags=("v1.0.0", "v2.0.0"))


def test_only_repo_like_specs_are_onboarded_never_bare_names(tmp_path):
    assert looks_like_repo("psf/requests") and looks_like_repo("https://github.com/psf/requests.git") and looks_like_repo(str(tmp_path))
    assert not looks_like_repo("django") and not looks_like_repo("requests")


def test_without_a_project_the_latest_release_is_used(tmp_path):
    r = auto_onboard(str(repo_with_two_releases(tmp_path)), root_of(tmp_path), use_pypi=False)
    assert r["tag"] == "v2.0.0" and r["name"] == "repo" and not r["reused"]


def test_the_release_your_project_uses_is_pinned_under_a_versioned_name(tmp_path):
    repo = repo_with_two_releases(tmp_path); root = root_of(tmp_path)
    proj = tmp_path / "myproject"; proj.mkdir(); (proj / "requirements.txt").write_text("repo==1.0.0\n")
    r = auto_onboard(str(repo), root, project=proj, use_pypi=False)
    assert r["tag"] == "v1.0.0" and r["name"] == "repo@1.0.0" and "version your project uses" in r["note"]


def test_a_project_on_the_latest_version_keeps_the_plain_name(tmp_path):
    repo = repo_with_two_releases(tmp_path); proj = tmp_path / "p"; proj.mkdir(); (proj / "requirements.txt").write_text("repo==2.0.0\n")
    assert auto_onboard(str(repo), root_of(tmp_path), project=proj, use_pypi=False)["name"] == "repo"


def test_a_version_range_cannot_pick_a_release_so_it_says_so(tmp_path):
    repo = repo_with_two_releases(tmp_path); proj = tmp_path / "p"; proj.mkdir(); (proj / "requirements.txt").write_text("repo>=1\n")
    r = auto_onboard(str(repo), root_of(tmp_path), project=proj, use_pypi=False)
    assert r["tag"] == "v2.0.0" and "does not say which version you use" in r["note"]


def test_a_library_the_project_does_not_list_is_noted(tmp_path):
    repo = repo_with_two_releases(tmp_path); proj = tmp_path / "p"; proj.mkdir(); (proj / "requirements.txt").write_text("other==1.0\n")
    assert "not listed" in auto_onboard(str(repo), root_of(tmp_path), project=proj, use_pypi=False)["note"]


def test_a_project_version_with_no_matching_release_is_refused_not_guessed(tmp_path):
    repo = repo_with_two_releases(tmp_path); proj = tmp_path / "p"; proj.mkdir(); (proj / "requirements.txt").write_text("repo==1.5.0\n")
    with pytest.raises(OnboardError, match="no release tag for that version"):
        auto_onboard(str(repo), root_of(tmp_path), project=proj, use_pypi=False)


def test_a_second_ask_reuses_the_registration(tmp_path):
    repo = repo_with_two_releases(tmp_path); root = root_of(tmp_path)
    auto_onboard(str(repo), root, use_pypi=False)
    r = auto_onboard(str(repo), root, use_pypi=False)
    assert r["reused"] and r["manifest"]["pages"] == 8


def test_a_repo_without_docs_is_refused_and_nothing_is_registered(tmp_path):
    repo = make_repo(tmp_path, {"src/a.py": "x"}); root = root_of(tmp_path)
    with pytest.raises(OnboardError, match="no docs folder found"): auto_onboard(str(repo), root, use_pypi=False)
    assert not (root / "data/libraries.json").exists()


def test_tag_for_version_treats_2_0_and_2_0_0_as_equal():
    refs = ["refs/tags/v2.0.0", "refs/tags/v1.9.0", "refs/tags/foo-3.1.0"]
    assert tag_for_version(refs, "2.0", "foo") == "v2.0.0" and tag_for_version(refs, "3.1.0", "foo") == "foo-3.1.0"
    assert tag_for_version(refs, "3.1.0", "bar") is None and tag_for_version(refs, "9.9.9", "foo") is None
