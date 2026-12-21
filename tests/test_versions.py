import json
from pathlib import Path

from pinned_docs.versions import compare, detect, library_names, lookup, version_check

PYD = {"name": "pydantic", "pip": "pydantic", "repo": "pydantic/pydantic", "tag": "v2.14.1"}


def w(tmp: Path, name: str, text: str) -> Path:
    p = tmp / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); return tmp


def test_requirements_exact_pin_and_range_and_extras(tmp_path):
    w(tmp_path, "requirements.txt", "# c\npydantic==2.0.1\nFlask[async]>=3.0,<4\n-r other.txt\nfoo @ https://x/y.whl\nbar==1.0 ; python_version<'3.9'\n")
    d = detect(tmp_path)
    assert d["pydantic"]["version"] == "2.0.1" and d["pydantic"]["kind"] == "pinned"
    assert d["flask"]["kind"] == "range" and d["flask"]["version"] == ">=3.0,<4"
    assert "bar" in d and "foo" not in d                      # a direct-URL install has no readable version


def test_name_normalisation_treats_dashes_underscores_dots_alike(tmp_path):
    w(tmp_path, "requirements.txt", "Scikit_Learn==1.5.0\n")
    assert lookup(detect(tmp_path), ["scikit-learn"])["version"] == "1.5.0"


def test_pyproject_pep621_and_poetry(tmp_path):
    w(tmp_path, "pyproject.toml", '[project]\ndependencies = ["httpx>=0.27", "rich==13.7.1"]\n[tool.poetry.dependencies]\npython = "^3.10"\nclick = "^8.1.0"\n')
    d = detect(tmp_path)
    assert d["httpx"]["kind"] == "range" and d["rich"]["version"] == "13.7.1" and d["click"]["version"] == "^8.1.0" and "python" not in d


def test_lockfile_version_beats_a_range(tmp_path):
    w(tmp_path, "requirements.txt", "pydantic>=2\n")
    w(tmp_path, "uv.lock", '[[package]]\nname = "pydantic"\nversion = "2.9.2"\n')
    d = detect(tmp_path)["pydantic"]
    assert d["version"] == "2.9.2" and d["kind"] == "resolved" and d["source"] == "uv.lock"


def test_node_go_cargo_ruby_files(tmp_path):
    w(tmp_path, "package.json", json.dumps({"dependencies": {"fastify": "^4.2.0", "vite": "5.1.0"}}))
    w(tmp_path, "package-lock.json", json.dumps({"packages": {"node_modules/fastify": {"version": "4.28.1"}}}))
    w(tmp_path, "go.mod", "module x\n\ngo 1.22\n\nrequire (\n\tgithub.com/spf13/cobra v1.8.0\n)\n")
    w(tmp_path, "Cargo.toml", '[dependencies]\ntokio = "1.35"\naxum = { version = "0.7" }\n')
    w(tmp_path, "Gemfile.lock", "GEM\n  specs:\n    rails (7.1.3)\n")
    d = detect(tmp_path)
    assert d["fastify"]["version"] == "4.28.1" and d["fastify"]["kind"] == "resolved"
    assert d["vite"]["kind"] == "pinned" and d["spf13/cobra"]["version"] == "1.8.0"
    assert d["axum"]["version"] == "0.7" and d["rails"]["version"] == "7.1.3"


def test_unreadable_files_do_not_crash(tmp_path):
    w(tmp_path, "package.json", "{not json"); w(tmp_path, "pyproject.toml", "= = =")
    assert detect(tmp_path) == {}


def test_compare_exact_versions():
    f = lambda v, k="resolved": {"version": v, "kind": k, "source": "uv.lock"}
    assert compare(f("2.14.1"), "v2.14.1")["verdict"] == "MATCH"
    assert compare(f("2.14.0"), "v2.14.1")["verdict"] == "PATCH_DIFF" and not compare(f("2.14.0"), "v2.14.1")["blocks"]
    assert compare(f("2.9.0"), "v2.14.1")["verdict"] == "MINOR_DIFF" and compare(f("2.9.0"), "v2.14.1")["blocks"]
    assert compare(f("1.10.2"), "v2.14.1")["verdict"] == "MAJOR_DIFF" and compare(f("1.10.2"), "v2.14.1")["blocks"]


def test_compare_ranges_ask_whether_the_pinned_version_could_satisfy_them():
    r = lambda v: {"version": v, "kind": "range", "source": "requirements.txt"}
    assert compare(r(">=2.0,<3"), "v2.14.1")["verdict"] == "RANGE_OK"
    assert compare(r("^2.1.0"), "v2.14.1")["verdict"] == "RANGE_OK"
    assert compare(r("~2.1.0"), "v2.14.1")["verdict"] == "OUT_OF_RANGE" and compare(r("~2.1.0"), "v2.14.1")["blocks"]
    assert compare(r("<2"), "v2.14.1")["verdict"] == "OUT_OF_RANGE"
    assert compare(r("^0.3.0"), "v0.3.9")["verdict"] == "RANGE_OK" and compare(r("^0.3.0"), "v0.4.0")["verdict"] == "OUT_OF_RANGE"


def test_unreadable_range_is_unknown_not_guessed():
    v = compare({"version": "weird-range-thing", "kind": "range", "source": "x"}, "v2.14.1")
    assert v["verdict"] == "UNKNOWN" and not v["blocks"]


def test_library_not_listed_is_reported_as_such():
    v = compare(None, "v2.14.1"); assert v["verdict"] == "NOT_LISTED" and not v["blocks"]


def test_version_check_end_to_end_with_fix_command(tmp_path):
    w(tmp_path, "requirements.txt", "pydantic==2.0.1\n")
    vc = version_check(PYD, tmp_path)
    assert vc["verdict"] == "MINOR_DIFF" and vc["blocks"]
    assert vc["fix"] == "pinned-docs add pydantic/pydantic --tag v2.0.1 --name pydantic@2.0.1"


def test_library_names_cover_pip_registry_and_repo_names():
    assert library_names({"name": "flask@3.0.0", "pip": "Flask", "repo": "pallets/flask"}) == ["flask", "Flask", "flask", "pallets/flask"]


def test_a_go_library_is_found_by_its_registered_owner_repo(tmp_path):
    w(tmp_path, "go.mod", "module x\n\nrequire github.com/spf13/cobra v1.8.0\n")
    cobra = {"name": "cobra", "repo": "spf13/cobra", "tag": "v1.10.2"}
    vc = version_check(cobra, tmp_path)
    assert vc["found"]["version"] == "1.8.0" and vc["verdict"] == "MINOR_DIFF"


def test_listed_without_a_version_means_any_version_so_the_docs_may_apply(tmp_path):
    w(tmp_path, "requirements.txt", "requests\n")
    vc = version_check({"name": "requests", "pip": "requests", "repo": "psf/requests", "tag": "v2.34.2"}, tmp_path)
    assert vc["verdict"] == "RANGE_OK" and not vc["blocks"]
