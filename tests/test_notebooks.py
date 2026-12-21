import json

import pytest
from test_onboard import make_repo, pages, root_of

from pinned_docs.onboard import choose_docs, onboard
from pinned_docs.quotes import check_quote
from pinned_docs.snapshot import DOC_SUFFIXES, ipynb_to_text, load_snapshot, manifest

WORDS = " ".join(f"word{i}" for i in range(700))


def nb(cells, lang="python", **kw):
    meta = {"kernelspec": {"language": lang, "name": lang}} if lang else {}
    return json.dumps({"nbformat": 4, "metadata": meta, "cells": cells, **kw})


def md(text): return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}
def code(text, out=""): return {"cell_type": "code", "metadata": {}, "execution_count": 1, "source": text.splitlines(keepends=True),
                                "outputs": [{"output_type": "stream", "name": "stdout", "text": [out]}] if out else []}


def notebook_pages(prefix, n):
    return {f"{prefix}/nb{i}.ipynb": nb([md(f"# Notebook {i}\n\n{WORDS}\n"), code(f"x = {i}\nprint(x)\n")]) for i in range(n)}


def test_markdown_as_written_code_as_fenced_blocks_in_order_and_outputs_ignored():
    t = ipynb_to_text(nb([md("# Title\n\nSome *text* here."), code("import os\nprint(1)", out="SECRET-OUTPUT-1"), md("Last cell.")]))
    assert t == "# Title\n\nSome *text* here.\n\n```python\nimport os\nprint(1)\n```\n\nLast cell.\n"
    assert "SECRET-OUTPUT-1" not in t


def test_source_may_be_a_string_or_a_list_and_empty_cells_are_skipped():
    cells = [{"cell_type": "markdown", "source": "A single string cell."}, md("   \n"), {"cell_type": "code", "source": ""}, md("Second.")]
    assert ipynb_to_text(nb(cells)) == "A single string cell.\n\nSecond.\n"


def test_language_comes_from_the_kernel_and_defaults_to_python():
    assert "```r\nx <- 1\n```" in ipynb_to_text(nb([code("x <- 1")], lang="r"))
    assert "```python\ny = 2\n```" in ipynb_to_text(nb([code("y = 2")], lang=None))


def test_old_nbformat_3_worksheets_are_read():
    raw = json.dumps({"nbformat": 3, "worksheets": [{"cells": [{"cell_type": "markdown", "source": ["Old format."]}]}]})
    assert ipynb_to_text(raw) == "Old format.\n"


@pytest.mark.parametrize("raw", ["not json", "[1, 2]", json.dumps({"cells": "x"}), json.dumps({"cells": []}), "{" * 50000])
def test_unreadable_or_empty_notebooks_give_none_never_a_crash(raw):
    assert ipynb_to_text(raw) is None


def test_fidelity_every_markdown_sentence_and_code_line_in_the_raw_json_is_in_the_text():
    """Checked against the raw JSON with separate code, so it does not just trust the converter."""
    cells = [md("# Guide\n\nCall `tf.compat.v1.disable_eager_execution()` first.\nThen run the model.\n"), code("a = 1\nb = a + 1\nprint(b)\n"), md("Done.")]
    raw = nb(cells); text = ipynb_to_text(raw)
    for c in json.loads(raw)["cells"]:
        for line in "".join(c["source"]).splitlines():
            if line.strip(): assert line in text, line


def test_notebooks_are_read_only_when_the_library_is_registered_with_them(tmp_path):
    (tmp_path / "docs").mkdir(); (tmp_path / "docs" / "a.ipynb").write_text(nb([md("hello notebook")])); (tmp_path / "docs" / "b.md").write_text("hello markdown")
    assert ".ipynb" not in DOC_SUFFIXES
    assert list(load_snapshot(tmp_path)) == ["docs/b.md"]                                  # defaults: existing libraries are unchanged
    assert list(load_snapshot(tmp_path, suffixes=(".md", ".ipynb"))) == ["docs/a.ipynb", "docs/b.md"]


def test_a_broken_or_oversized_notebook_is_skipped_not_fatal(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir(); (tmp_path / "docs" / "bad.ipynb").write_text("{broken"); (tmp_path / "docs" / "ok.ipynb").write_text(nb([md("fine")]))
    assert list(load_snapshot(tmp_path, suffixes=(".ipynb",))) == ["docs/ok.ipynb"]
    import pinned_docs.snapshot as sn
    monkeypatch.setattr(sn, "MAX_NOTEBOOK_BYTES", 5)
    with pytest.raises(sn.SnapshotError): sn.load_snapshot(tmp_path, suffixes=(".ipynb",))


def test_a_quote_from_a_notebook_cell_verifies_against_the_converted_text(tmp_path):
    (tmp_path / "docs").mkdir(); (tmp_path / "docs" / "m.ipynb").write_text(nb([md("tf.contrib was removed in TensorFlow 2.0 and has no direct replacement.")]))
    pages_ = load_snapshot(tmp_path, suffixes=(".ipynb",))
    assert check_quote("tf.contrib was removed in TensorFlow 2.0", "docs/m.ipynb", pages_).ok
    assert not check_quote("tf.contrib was kept in TensorFlow 2.0", "docs/m.ipynb", pages_).ok


def test_onboarding_picks_both_notebooks_and_markdown_when_both_are_common():
    r = choose_docs(list(notebook_pages("site/en/guide", 12)) + list(pages("site/en/r1", 10)))
    assert r["suffixes"] == [".ipynb", ".md"] and r["docs"] == "site/en"


def test_onboarding_registers_a_notebook_only_docs_repo_and_reads_it(tmp_path):
    repo = make_repo(tmp_path, notebook_pages("docs", 8)); root = root_of(tmp_path)
    r = onboard(str(repo), root, use_pypi=False)
    assert r["suffixes"] == [".ipynb"] and r["manifest"]["pages"] == 8 and r["manifest"]["words"] > 5000
    entry = json.load(open(root / "data/libraries.json"))["libraries"][0]
    assert entry["suffixes"] == [".ipynb"]                                                 # stored, so later loads read notebooks too


def test_a_repo_whose_notebooks_cannot_be_parsed_is_refused_not_registered_empty(tmp_path):
    from pinned_docs.onboard import OnboardError
    repo = make_repo(tmp_path, pages("docs", 8, ".ipynb")); root = root_of(tmp_path)     # files named .ipynb but not JSON
    with pytest.raises(OnboardError, match="nothing readable"): onboard(str(repo), root, use_pypi=False)
    assert not (root / "data/libraries.json").exists()
