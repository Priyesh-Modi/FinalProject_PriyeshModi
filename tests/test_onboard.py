import json
import subprocess
from pathlib import Path

import pytest

from pinned_docs.onboard import OnboardError, choose_docs, onboard, pick_tag

WORDS = " ".join(f"word{i}" for i in range(700))   # one page ~ 700 words, so 8 pages clear the 5000-word floor


def make_repo(tmp: Path, files: dict[str, str], tags=("v1.0.0",)) -> Path:
    r = tmp / "repo"; r.mkdir()
    g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                                  cwd=r, capture_output=True, text=True, check=True)
    g("init", "-q", "-b", "main")
    for p, t in files.items():
        (r / p).parent.mkdir(parents=True, exist_ok=True); (r / p).write_text(t)
    g("add", "-A"); g("commit", "-q", "-m", "x")
    for t in tags: g("tag", t)
    return r


def pages(prefix: str, n: int, ext: str = ".md") -> dict[str, str]:
    return {f"{prefix}/page{i}{ext}": f"# Page {i}\n\n{WORDS}\n" for i in range(n)}


def root_of(tmp: Path) -> Path:
    (tmp / "proj/data").mkdir(parents=True); return tmp / "proj"


def test_plain_docs_folder_is_found(tmp_path):
    repo = make_repo(tmp_path, {**pages("docs", 8), "src/main.py": "x", "README.md": "readme"})
    r = onboard(str(repo), root_of(tmp_path), use_pypi=False)
    assert r["docs"] == "docs" and r["suffixes"] == [".md"] and r["tag"] == "v1.0.0" and r["manifest"]["pages"] == 8


def test_registration_writes_registry_and_lock(tmp_path):
    repo = make_repo(tmp_path, pages("docs", 8)); root = root_of(tmp_path)
    onboard(str(repo), root, name="mylib", use_pypi=False)
    reg = json.load(open(root / "data/libraries.json"))["libraries"]; lock = json.load(open(root / "data/libraries.lock.json"))["libraries"]
    assert reg[0]["name"] == "mylib" and lock[0]["status"] == "ok" and lock[0]["manifest"]["pages"] == 8


def test_duplicate_name_is_refused_unless_forced(tmp_path):
    repo = make_repo(tmp_path, pages("docs", 8)); root = root_of(tmp_path)
    onboard(str(repo), root, name="x", use_pypi=False)
    with pytest.raises(OnboardError, match="already registered"): onboard(str(repo), root, name="x", use_pypi=False)
    assert onboard(str(repo), root, name="x", use_pypi=False, force=True)["name"] == "x"


def test_translations_are_dropped_and_english_is_chosen(tmp_path):
    files = {**pages("docs/en/docs", 8), **pages("docs/de/docs", 20), **pages("docs/fr/docs", 20), **pages("docs/es/docs", 20)}
    r = choose_docs(list(files))
    assert r["docs"] == "docs/en/docs"


def test_descends_into_the_dominant_child_folder():
    files = list(pages("doc/source", 40, ".rst")) + list(pages("doc/cheatsheet", 2, ".rst"))
    r = choose_docs(files)
    assert r["docs"] == "doc/source" and r["suffixes"] == [".rst"]


def test_txt_is_accepted_only_when_it_dominates():
    django_like = choose_docs(list(pages("docs", 30, ".txt")))
    assert django_like["suffixes"] == [".txt"]
    noisy = choose_docs(list(pages("docs", 30, ".md")) + ["docs/requirements.txt", "docs/robots.txt"])
    assert noisy["suffixes"] == [".md"]


def test_both_md_and_rst_are_kept_when_both_are_common():
    r = choose_docs(list(pages("docs", 10, ".md")) + list(pages("docs/ref", 10, ".rst")))
    assert r["suffixes"] == [".md", ".rst"]


def test_changelog_and_license_pages_are_not_counted():
    files = list(pages("docs", 6)) + ["docs/CHANGELOG.md", "docs/LICENSE.md"]
    assert choose_docs(files)["files"] == 6


def test_no_docs_folder_is_refused_with_a_reason(tmp_path):
    repo = make_repo(tmp_path, {"src/main.rs": "fn main(){}", "README.md": "readme"})
    root = root_of(tmp_path)
    with pytest.raises(OnboardError, match="no docs folder found"): onboard(str(repo), root, use_pypi=False)
    assert not (root / "data/libraries.json").exists()      # nothing registered


def test_too_small_docs_are_refused_and_not_registered(tmp_path):
    repo = make_repo(tmp_path, {f"docs/p{i}.md": "tiny page" for i in range(6)}); root = root_of(tmp_path)
    with pytest.raises(OnboardError, match="too small"): onboard(str(repo), root, use_pypi=False)
    assert not (root / "data/libraries.json").exists() and not (root / "data/snapshots/repo").exists()


def test_asciidoc_docs_are_now_supported(tmp_path):
    repo = make_repo(tmp_path, pages("docs", 8, ".adoc"))
    r = onboard(str(repo), root_of(tmp_path), use_pypi=False)
    assert r["suffixes"] == [".adoc"] and r["manifest"]["pages"] == 8


def test_notebook_only_docs_are_still_refused(tmp_path):
    repo = make_repo(tmp_path, pages("docs", 8, ".ipynb"))
    with pytest.raises(OnboardError, match="no docs folder found"): onboard(str(repo), root_of(tmp_path), use_pypi=False)    # fewer than 10: generic reason


def test_tag_choice_ignores_other_packages_tags():
    refs = ["refs/tags/v1.2.0", "refs/tags/v1.10.0", "refs/tags/core-v9.9.9", "refs/tags/v2.0.0rc1", "refs/tags/v1.10.0^{}"]
    assert pick_tag(refs, "pydantic") == ("v1.10.0", "strict")          # core-v9.9.9 is another package


def test_project_that_changed_its_tag_scheme_gets_the_newest_not_the_old_scheme():
    svelte = ["refs/tags/v3.59.2", "refs/tags/svelte@5.1.2", "refs/tags/svelte@5.63.0", "refs/tags/@sveltejs/kit@2.0.0"]
    assert pick_tag(svelte, "svelte") == ("svelte@5.63.0", "repo-name-prefix")
    axum = ["refs/tags/v0.4.0", "refs/tags/axum-v0.8.8", "refs/tags/axum-v0.8.9", "refs/tags/axum-core-v0.5.0"]
    assert pick_tag(axum, "axum") == ("axum-v0.8.9", "repo-name-prefix")


def test_plain_tags_still_win_when_they_are_newer_than_prefixed_ones():
    assert pick_tag(["refs/tags/v2.0.0", "refs/tags/foo-1.0.0"], "foo") == ("v2.0.0", "strict")


def test_foreign_prefix_is_used_only_as_a_flagged_last_resort():
    assert pick_tag(["refs/tags/svelte-5.1.2", "refs/tags/svelte-4.0.0"]) == ("svelte-5.1.2", "other-prefix-unverified")


def test_no_tags_is_refused():
    with pytest.raises(OnboardError, match="no stable release tag"): pick_tag(["refs/tags/nightly", "refs/tags/v1.0.0-rc1"], "x")


def test_translations_beside_root_english_are_dropped_even_without_an_en_folder():
    files = list(pages("docs/pages", 10)) + list(pages("docs/es/pages", 30)) + list(pages("docs/fr/pages", 30)) + list(pages("docs/zh/pages", 30))
    r = choose_docs(files)
    assert r["docs"] == "docs/pages" and r["files"] == 10          # axios layout


def test_does_not_drop_sibling_sections_when_one_is_merely_the_largest():
    files = (list(pages("docs/pages/advanced", 25)) + list(pages("docs/pages/getting-started", 5)) + list(pages("docs/pages/misc", 4))
             + list(pages("docs/es/pages", 30)) + list(pages("docs/fr/pages", 30)) + list(pages("docs/zh/pages", 30)))
    r = choose_docs(files)
    assert r["docs"] == "docs/pages" and r["files"] == 34          # axios layout: all three sections kept


def test_a_folder_of_only_language_dirs_is_not_emptied():
    files = list(pages("docs/de", 8)) + list(pages("docs/fr", 8)) + list(pages("docs/es", 8))
    assert choose_docs(files)["files"] == 24


def test_never_narrows_the_docs_to_a_tutorial_folder():
    files = list(pages("site/content/tutorial", 90)) + list(pages("site/content/docs", 6))
    assert choose_docs(files)["docs"] == "site/content"


def test_notebook_dominated_docs_are_refused_with_the_true_reason(tmp_path):
    files = list(pages("documentation/docs", 15, ".ipynb")) + ["documentation/docs/stray.md"]
    with pytest.raises(OnboardError, match=r"\.ipynb.*not supported yet"): choose_docs(files)


def test_explicit_docs_path_skips_detection(tmp_path):
    repo = make_repo(tmp_path, pages("handbook/text", 8))
    r = onboard(str(repo), root_of(tmp_path), docs="handbook/text", use_pypi=False)
    assert r["docs"] == "handbook/text"


def test_a_deeply_nested_internal_docs_folder_is_refused_not_registered():
    files = list(pages("compiler/packages/babel-plugin/docs/passes", 12)) + list(pages("compiler/docs", 3)) + ["README.md", "packages/react/index.js"]
    with pytest.raises(OnboardError, match="nested .* levels deep inside a sub-package"): choose_docs(files)


def test_a_three_level_docs_folder_like_axum_is_still_accepted():
    assert choose_docs(list(pages("axum/src/docs", 12)))["docs"] == "axum/src/docs"
