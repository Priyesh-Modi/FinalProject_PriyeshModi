import json
from pinned_docs.agent import Agent
from pinned_docs.models import Replay
from pinned_docs.retrieval import code_intent
from pinned_docs.snapshot import included_dirs, load_examples


def test_included_dirs_counts_outside_folders_only():
    pages = {"a.md": "{* ../../docs_src/x/t1.py hl[1] *}\n{* ../../docs_src/x/t2.py *}\n.. literalinclude:: ../examples/demo.py\n.. include:: ../CHANGES.rst\n{* docs/en/docs/y.py *}"}
    assert included_dirs(pages) == {"docs_src": 2, "examples": 1}


def test_load_examples_collapses_variants(tmp_path):
    d = tmp_path / "docs_src" / "sec"; d.mkdir(parents=True)
    for n in ("tutorial001.py", "tutorial001_py39.py", "tutorial001_an_py310.py", "tutorial001_an_py39.py", "tutorial002.py"):
        (d / n).write_text(f"# {n}\nx = 1\n")
    (d / "notes.md").write_text("not code"); (d / "big.py").write_text("x" * 70_000)
    got = load_examples(tmp_path, ["docs_src", "missing"])
    assert sorted(got) == ["docs_src/sec/tutorial001_an_py310.py", "docs_src/sec/tutorial002.py"]


def test_code_intent():
    assert code_intent("Show me an example of JWT login") and code_intent("How do I add CORS?")
    assert not code_intent("What is the default timeout?")


def test_example_passages_only_for_code_questions_and_quotes_verify():
    pages = {"docs/a.md": "Security overview. OAuth2 password flow is described here at length for readers."}
    ex = {"docs_src/sec/t1.py": "from fastapi import FastAPI\noauth2_scheme = OAuth2PasswordBearer(tokenUrl='token')\napp = FastAPI()\n"}
    ans = {"claims": [{"text": "a bearer scheme is declared", "quote": "oauth2_scheme = OAuth2PasswordBearer(tokenUrl='token')", "source": "docs_src/sec/t1.py"}], "code": None}
    ag = Agent("lib", "1", pages, Replay_of(ans), k=3, example_pages=ex)
    r = ag.ask("Show me an example of OAuth2 password login")
    assert r["status"] == "QUOTES_FOUND" and r["example_passages"] == 1 and r["retrieved"][-1].get("example")
    r2 = ag.ask("What does the OAuth2 password flow describe")
    assert "example_passages" not in r2


def Replay_of(ans):
    return lambda prompt: json.dumps(ans)
