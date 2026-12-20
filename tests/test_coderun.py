import os
import sys
from pathlib import Path

import pytest

from pinned_docs.coderun import pip_spec, run_snippet, unsafe_reason, venv_python

PY = sys.executable


def st(code, **kw): return run_snippet(code, PY, **kw)["status"]


def test_clean_snippet_is_ok():
    r = run_snippet("print(1 + 1)", PY); assert r["status"] == "CODE_OK" and r["stdout"].strip() == "2"


def test_exception_is_code_error():
    r = run_snippet("1 / 0", PY); assert r["status"] == "CODE_ERROR" and "ZeroDivisionError" in r["detail"]


def test_syntax_error_is_code_error_not_unsafe():
    assert st("def f(:\n  pass") == "CODE_ERROR"


def test_deprecation_warning_fails_the_snippet():
    assert st("import warnings\nwarnings.warn('old name', DeprecationWarning)\n") == "CODE_DEPRECATION"


def test_other_warnings_do_not_fail_it():
    assert st("import warnings\nwarnings.warn('hmm', UserWarning)\n") == "CODE_OK"


def test_timeout():
    assert st("while True:\n    pass\n", timeout=2) == "CODE_TIMEOUT"


@pytest.mark.parametrize("code", [
    "import subprocess\nsubprocess.run(['ls'])",
    "import socket",
    "from urllib.request import urlopen",
    "import os\nos.system('echo hi')",
    "eval('1+1')",
    "open('x.txt', 'w').write('x')",
    "app.run()",
    "from pathlib import Path\nPath('x').write_text('x')",
])
def test_unsafe_snippets_are_refused_and_not_run(code):
    assert st(code) == "CODE_UNSAFE"


def test_asyncio_run_is_allowed():
    assert st("import asyncio\nasyncio.run(asyncio.sleep(0))") == "CODE_OK"


def test_api_key_is_not_visible_to_the_snippet(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    r = run_snippet("import os\nprint(os.environ.get('ANTHROPIC_API_KEY'))", PY)
    assert r["stdout"].strip() == "None"


def test_runs_in_a_temp_directory_not_the_repo():
    r = run_snippet("import os\nprint(os.getcwd())", PY)
    assert str(Path(__file__).resolve().parents[1]) not in r["stdout"]


def test_KNOWN_GAP_guard_is_not_a_sandbox_dynamic_access_gets_through():
    # Documented limit, not a feature: a static guard cannot see names built at run time.
    sneaky = "b = __builtins__\nf = getattr(b, 'ev' + 'al')\nprint(f('1+1'))"
    assert unsafe_reason(sneaky) is None


def test_pip_spec_strips_v_and_needs_a_mapping():
    assert pip_spec({"pip": "pydantic", "tag": "v2.14.1"}) == "pydantic==2.14.1"
    assert pip_spec({"tag": "3.1.3"}) is None


# --- known-answer tests against the REAL pinned library: need network + pip, so opt-in ---
net = pytest.mark.skipif(os.environ.get("PINNED_NET_TESTS") != "1", reason="set PINNED_NET_TESTS=1 (installs pydantic==2.14.1)")
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def pyd():
    return venv_python("pydantic==2.14.1", ROOT / "data" / "venvs")


@net
def test_pydantic_new_name_runs(pyd):
    code = "from pydantic import BaseModel\nclass M(BaseModel):\n    x: int\nprint(M(x=1).model_dump())"
    r = run_snippet(code, pyd); assert r["status"] == "CODE_OK" and "{'x': 1}" in r["stdout"]


@net
def test_pydantic_v1_name_is_caught_as_deprecation(pyd):
    code = "from pydantic import BaseModel\nclass M(BaseModel):\n    x: int\nprint(M(x=1).dict())"
    assert run_snippet(code, pyd)["status"] == "CODE_DEPRECATION"


@net
def test_pydantic_nonexistent_method_is_an_error(pyd):
    code = "from pydantic import BaseModel\nclass M(BaseModel):\n    x: int\nM(x=1).model_to_yaml()"
    assert run_snippet(code, pyd)["status"] == "CODE_ERROR"


def test_code_check_reports_not_run_when_library_has_no_pip_mapping(tmp_path):
    from pinned_docs.cli import code_check
    r = code_check({"name": "django", "tag": "6.1.4"}, "print(1)", tmp_path)
    assert r["status"] == "CODE_NOT_RUN" and "not implemented" in r["detail"]


def test_code_check_reports_not_run_when_venv_cannot_be_built(tmp_path, monkeypatch):
    import pinned_docs.coderun as cr
    from pinned_docs.cli import code_check
    monkeypatch.setattr(cr, "venv_python", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("offline")))
    r = code_check({"name": "x", "pip": "x", "tag": "1.0"}, "print(1)", tmp_path)
    assert r["status"] == "CODE_NOT_RUN" and "offline" in r["detail"]


def test_undefined_name_is_incomplete_not_a_wrong_api():
    assert run_snippet("app.config.update(X=1)", PY)["status"] == "CODE_INCOMPLETE"


def test_missing_third_party_module_is_a_dependency_not_an_api_error():
    assert run_snippet("import not_a_real_pkg_xyz", PY, lib_module="pydantic")["status"] == "CODE_MISSING_DEPENDENCY"


def test_missing_module_under_the_librarys_own_name_stays_a_real_error():
    r = run_snippet("import json.not_a_submodule", PY, lib_module="json")
    assert r["status"] == "CODE_ERROR"          # made-up import inside the pinned library


# --- break-attempt regression tests: each of these got through the static guard (reports/break/1_*) ---
from pinned_docs.coderun import sandbox_available

needs_sb = pytest.mark.skipif(not sandbox_available(), reason="needs macOS sandbox-exec")


@needs_sb
def test_sandbox_blocks_reading_a_file_outside_the_run(tmp_path):
    secret = tmp_path / "secret.txt"; secret.write_text("CANARY-SECRET")
    code = f"from pathlib import Path\nprint(Path({str(secret)!r}).read_text())"
    r = run_snippet(code, PY)
    assert unsafe_reason(code) is None                  # the guard alone lets it through
    assert "CANARY-SECRET" not in r["stdout"] and r["status"] == "CODE_ERROR" and r["sandboxed"]


@needs_sb
def test_sandbox_blocks_writing_outside_the_run(tmp_path):
    target = tmp_path / "out.txt"
    code = f"import io\nio.open({str(target)!r}, 'w').write('x')"
    assert unsafe_reason(code) is None
    assert run_snippet(code, PY)["status"] == "CODE_ERROR" and not target.exists()


@needs_sb
def test_sandbox_blocks_network_even_when_the_import_is_hidden():
    code = ("import importlib\ns = importlib.import_module('sock' + 'et').socket()\n"
            "s.settimeout(2)\ns.connect(('1.1.1.1', 80))\nprint('CONNECTED')")
    assert unsafe_reason(code) is None
    r = run_snippet(code, PY); assert "CONNECTED" not in r["stdout"] and r["status"] == "CODE_ERROR"


@needs_sb
def test_snippet_can_still_write_inside_its_own_temp_dir():
    assert run_snippet("import io\nio.open('ok.txt', 'w').write('x')\nprint(io.open('ok.txt').read())", PY)["stdout"].strip() == "x"


def test_require_mode_refuses_when_no_sandbox_is_available(monkeypatch):
    import pinned_docs.coderun as cr
    monkeypatch.setattr(cr, "sandbox_available", lambda: False)
    r = run_snippet("print(1)", PY, sandbox="require")
    assert r["status"] == "CODE_NOT_RUN" and "sandbox" in r["detail"]


@net
def test_pydantic_known_answers_still_hold_inside_the_sandbox(pyd):
    code = "from pydantic import BaseModel\nclass M(BaseModel):\n    x: int\nprint(M(x=1).model_dump())"
    r = run_snippet(code, pyd, sandbox="require"); assert r["status"] == "CODE_OK" and r["sandboxed"]


def test_the_cli_line_always_says_whether_the_snippet_ran_in_the_sandbox():
    from pinned_docs.cli import code_status_line
    ok = {"status": "CODE_OK", "detail": "exited 0", "ran_against": "pydantic==2.14.1"}
    assert "inside the OS sandbox" in code_status_line({**ok, "sandboxed": True})
    assert "NOT sandboxed" in code_status_line({**ok, "sandboxed": False})
    assert "NOT sandboxed" in code_status_line(ok)                    # unknown counts as not sandboxed: never claim safety by default
    assert code_status_line(None).startswith("NOT run-checked")
