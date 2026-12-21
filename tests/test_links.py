import json

import pytest

from pinned_docs import onboard as ob
from pinned_docs.links import LinkError, resolve
from pinned_docs.net import NetError
from pinned_docs.onboard import OnboardError, tag_for_prefix

TAGS = ["3.1.0", "3.1.9", "3.0.6", "2.3.8", "v1.0.0"]
HEADS = ["main", "release/3.x"]
REFS = lambda url: (TAGS, HEADS)


def fake_rtd(slug_to_repo):
    def fetch(url):
        slug = url.rsplit("slug=", 1)[1]
        if slug not in slug_to_repo: return {"count": 0, "results": []}
        repo, typ = slug_to_repo[slug]
        return {"count": 1, "results": [{"slug": slug, "repo": repo, "repo_type": typ}]}
    return fetch


def test_things_that_are_not_links_are_left_alone():
    for spec in ("pallets/flask", "git@github.com:pallets/flask.git", "/tmp/some/repo", "django"):
        assert resolve(spec, REFS) is None


def test_a_plain_github_repo_link_becomes_owner_repo():
    r = resolve("https://github.com/pallets/flask", REFS); assert r["repo"] == "pallets/flask" and "tag" not in r and "docs" not in r
    assert resolve("https://github.com/pallets/flask.git", REFS)["repo"] == "pallets/flask"
    assert resolve("https://github.com/pallets/flask/", REFS)["repo"] == "pallets/flask"


def test_a_github_folder_link_on_a_branch_gives_the_docs_folder_and_says_the_branch_is_not_a_release():
    r = resolve("https://github.com/pallets/flask/tree/main/docs", REFS)
    assert r["repo"] == "pallets/flask" and r["docs"] == "docs" and "tag" not in r
    assert any("branch 'main'" in n and "latest release" in n for n in r["notes"])


def test_a_github_folder_link_on_a_tag_pins_that_release():
    r = resolve("https://github.com/pallets/flask/tree/2.3.8/docs/tutorial", REFS)
    assert r["tag"] == "2.3.8" and r["docs"] == "docs/tutorial"


def test_a_branch_name_with_a_slash_is_matched_whole():
    r = resolve("https://github.com/pallets/flask/tree/release/3.x/docs", REFS)
    assert r["docs"] == "docs" and any("release/3.x" in n for n in r["notes"])


def test_a_file_link_uses_the_files_folder():
    assert resolve("https://github.com/pallets/flask/blob/main/docs/quickstart.rst", REFS)["docs"] == "docs"


def test_a_ref_that_does_not_exist_is_refused_not_guessed():
    with pytest.raises(LinkError, match="neither a tag nor a branch"): resolve("https://github.com/pallets/flask/tree/nope/docs", REFS)


def test_readthedocs_subdomain_with_a_release_version():
    f = fake_rtd({"requests": ("https://github.com/psf/requests.git", "git")})
    r = resolve("https://requests.readthedocs.io/en/2.3.8/user/quickstart/", fetch=f)
    assert r["repo"] == "psf/requests" and r["version"] == "2.3.8" and r["via"] == "Read the Docs link"


def test_readthedocs_series_selects_the_newest_release_in_it():
    f = fake_rtd({"flask": ("https://github.com/pallets/flask", "git")})
    assert resolve("https://flask.readthedocs.io/en/3.1.x/", fetch=f)["version_prefix"] == "3.1"
    assert tag_for_prefix(["refs/tags/3.1.0", "refs/tags/3.1.9", "refs/tags/3.0.6", "refs/tags/3.2.0"], "3.1") == "3.1.9"


def test_readthedocs_stable_and_latest_use_the_latest_release_and_say_so():
    f = fake_rtd({"flask": ("https://github.com/pallets/flask", "git")})
    for v in ("stable", "latest"):
        r = resolve(f"https://flask.readthedocs.io/en/{v}/", fetch=f)
        assert "version" not in r and "tag" not in r and any("latest release tag" in n for n in r["notes"])


def test_readthedocs_projects_page_link():
    f = fake_rtd({"attrs": ("https://github.com/python-attrs/attrs.git", "git")})
    assert resolve("https://readthedocs.org/projects/attrs/", fetch=f)["repo"] == "python-attrs/attrs"


def test_unknown_readthedocs_project_is_refused_with_the_custom_domain_hint():
    with pytest.raises(LinkError, match="no project named 'nopeproj'.*custom domain"): resolve("https://nopeproj.readthedocs.io/en/latest/", fetch=fake_rtd({}))


def test_a_failed_lookup_is_not_reported_as_a_missing_project():
    def boom(url): raise NetError("cannot reach x")
    with pytest.raises(LinkError, match="failed lookup, not proof"): resolve("https://x.readthedocs.io/en/latest/", fetch=boom)


def test_a_non_git_readthedocs_project_is_refused():
    with pytest.raises(LinkError, match="not backed by a git repository"): resolve("https://x.readthedocs.io/en/latest/", fetch=fake_rtd({"x": ("https://hg.example/x", "hg")}))


def test_other_websites_are_not_resolved():
    assert resolve("https://flask.palletsprojects.com/en/stable/", REFS) is None      # passed through; onboarding then explains


def test_onboarding_a_website_gives_a_helpful_refusal(tmp_path):
    with pytest.raises(OnboardError, match="documentation website rather than a git repository"):
        ob.list_refs("https://flask.palletsprojects.com/en/stable/")


def test_the_pypi_lookup_distinguishes_failure_from_not_found(monkeypatch):
    from pinned_docs.net import NotFound
    monkeypatch.setattr(ob, "get_json", lambda u: (_ for _ in ()).throw(NotFound(u)))
    name, why = ob._pypi_name(["x"], "1.0"); assert name is None and "no PyPI package" in why
    monkeypatch.setattr(ob, "get_json", lambda u: (_ for _ in ()).throw(NetError("cannot reach")))
    name, why = ob._pypi_name(["x"], "1.0"); assert name is None and "lookup failed" in why
    monkeypatch.setattr(ob, "get_json", lambda u: {"info": {}})
    assert ob._pypi_name(["Flask"], "3.0.0") == ("flask", None)


def test_a_link_flows_through_onboarding_with_its_release_and_docs_folder(tmp_path, monkeypatch):
    from test_onboard import make_repo, pages, root_of
    repo = make_repo(tmp_path, {**pages("handbook", 8), **pages("docs", 9)}, tags=("v1.0.0", "v2.0.0"))
    monkeypatch.setattr(ob, "resolve_link", lambda spec: {"via": "GitHub link", "repo": str(repo), "tag": "v1.0.0", "docs": "handbook", "notes": ["n"]} if spec == "LINK" else None)
    root = root_of(tmp_path)
    r = ob.onboard("LINK", root, use_pypi=False)
    assert r["tag"] == "v1.0.0" and r["tag_how"] == "from link" and r["docs"] == "handbook" and r["manifest"]["pages"] == 8 and r["link"]["via"] == "GitHub link"


def test_auto_onboard_with_a_link_to_an_old_release_gets_a_versioned_name(tmp_path, monkeypatch):
    from test_onboard import make_repo, pages, root_of
    repo = make_repo(tmp_path, pages("docs", 8), tags=("v1.0.0", "v2.0.0"))
    monkeypatch.setattr(ob, "resolve_link", lambda spec: {"via": "Read the Docs link", "repo": str(repo), "version": "1.0.0", "notes": ["x"]} if spec == "LINK" else None)
    r = ob.auto_onboard("LINK", root_of(tmp_path), use_pypi=False)
    assert r["tag"] == "v1.0.0" and r["name"] == "repo@1.0.0"
    assert r["link"]["via"] == "Read the Docs link"          # the CLI prints this decision; it must survive onboarding


def test_a_link_to_a_version_that_has_no_release_is_refused(tmp_path, monkeypatch):
    from test_onboard import make_repo, pages, root_of
    repo = make_repo(tmp_path, pages("docs", 8), tags=("v1.0.0",))
    monkeypatch.setattr(ob, "resolve_link", lambda spec: {"via": "Read the Docs link", "repo": str(repo), "version": "9.9.9", "notes": []} if spec == "LINK" else None)
    with pytest.raises(OnboardError, match="no release tag for it"): ob.auto_onboard("LINK", root_of(tmp_path), use_pypi=False)
