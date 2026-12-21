import importlib.util, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("ask_many", ROOT / "scripts/ask_many.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_command_model_passes_the_prompt_on_stdin_and_returns_stdout():
    m = _load(); cmd = f'{sys.executable} -c "import sys; print(sys.stdin.read().upper())"'
    assert m.CommandModel(cmd)("hello").strip() == "HELLO"


def test_command_model_reports_a_failing_command():
    import pytest
    from pinned_docs.models import ModelError
    m = _load()
    with pytest.raises(ModelError): m.CommandModel(f'{sys.executable} -c "import sys; sys.exit(3)"')("x")


def test_unknown_library_is_refused_cleanly(tmp_path, capsys):
    m = _load(); q = tmp_path / "q.txt"; q.write_text("What is this?\n")
    assert m.main(["--lib", "no-such-library", "--questions", str(q)]) == 2
    assert "not registered" in capsys.readouterr().err
