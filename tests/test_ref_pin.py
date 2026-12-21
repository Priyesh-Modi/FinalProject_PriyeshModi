import json

import pytest
from test_onboard import make_repo, pages, root_of

from pinned_docs import onboard as ob
from pinned_docs.onboard import OnboardError, auto_onboard, onboard
from pinned_docs.versions import version_check


def tagless_repo(tmp_path):
    return make_repo(tmp_path, pages("docs", 8), tags=())


def test_a_repo_with_no_release_tags_is_refused_and_the_message_offers_ref(tmp_path):
    with pytest.raises(OnboardError, match="--ref <branch>.*snapshot, NOT a release"):
        onboard(str(tagless_repo(tmp_path)), root_of(tmp_path), use_pypi=False)


def test_ref_pins_the_current_commit_and_records_it_as_a_snapshot(tmp_path):
    root = root_of(tmp_path)
    r = onboard(str(tagless_repo(tmp_path)), root, ref="main", use_pypi=False)
    assert r["pinned_to"] == "commit" and len(r["commit"]) == 40 and r["tag"] == f"main@{r['commit'][:7]}" and r["commit_date"][:4].isdigit()
    entry = json.load(open(root / "data/libraries.json"))["libraries"][0]
    lock = json.load(open(root / "data/libraries.lock.json"))["libraries"][0]
    assert entry["pinned_to"] == "commit" and entry["ref"] == "main" and lock["commit"] == r["commit"] and lock["manifest"]["pages"] == 8
    assert r["pip"] is None and "not a release" in r["pip_note"]


def test_head_means_the_default_branch(tmp_path):
    assert onboard(str(tagless_repo(tmp_path)), root_of(tmp_path), ref="HEAD", use_pypi=False)["ref"] == "main"


def test_ref_and_tag_together_are_refused(tmp_path):
    with pytest.raises(OnboardError, match="cannot be combined"):
        onboard(str(make_repo(tmp_path, pages("docs", 8))), root_of(tmp_path), ref="main", tag="v1.0.0", use_pypi=False)


def test_a_ref_that_does_not_exist_is_refused_not_guessed(tmp_path):
    with pytest.raises(OnboardError, match="cannot clone|clone failed"):
        onboard(str(tagless_repo(tmp_path)), root_of(tmp_path), ref="no-such-branch", use_pypi=False)


def test_the_version_gate_never_compares_a_commit_snapshot_with_a_version(tmp_path):
    lib = {"name": "react", "repo": "o/react", "tag": "main@abc1234", "pinned_to": "commit", "ref": "main", "commit": "abc1234" * 5, "commit_date": "2026-12-20T10:00:00Z"}
    proj = tmp_path / "p"; proj.mkdir(); (proj / "requirements.txt").write_text("react==18.2.0\n")
    vc = version_check(lib, proj)
    assert vc["verdict"] == "UNPINNED_COMMIT" and not vc["blocks"] and "not a release" in vc["detail"] and "18.2.0" in vc["detail"]


def test_auto_onboard_with_ref_reuses_the_snapshot_instead_of_silently_moving_it(tmp_path):
    repo = tagless_repo(tmp_path); root = root_of(tmp_path)
    first = auto_onboard(str(repo), root, ref="main", use_pypi=False)
    assert not first["reused"] and "NOT a release" in first["note"]
    second = auto_onboard(str(repo), root, ref="main", use_pypi=False)
    assert second["reused"] and second["commit"] == first["commit"]


def test_a_link_to_a_branch_of_a_repo_with_no_releases_pins_that_branch_and_says_so(tmp_path, monkeypatch):
    repo = tagless_repo(tmp_path)
    monkeypatch.setattr(ob, "resolve_link", lambda spec: {"via": "GitHub link", "repo": str(repo), "branch": "main", "notes": ["branch"]} if spec == "LINK" else None)
    r = onboard("LINK", root_of(tmp_path), use_pypi=False)
    assert r["pinned_to"] == "commit" and r["tag_how"] == "commit (from link)"


def test_a_link_to_a_branch_of_a_repo_WITH_releases_still_uses_the_latest_release(tmp_path, monkeypatch):
    repo = make_repo(tmp_path, pages("docs", 8), tags=("v1.0.0", "v2.0.0"))
    monkeypatch.setattr(ob, "resolve_link", lambda spec: {"via": "GitHub link", "repo": str(repo), "branch": "main", "notes": []} if spec == "LINK" else None)
    r = onboard("LINK", root_of(tmp_path), use_pypi=False)
    assert r["tag"] == "v2.0.0" and r.get("pinned_to") is None
