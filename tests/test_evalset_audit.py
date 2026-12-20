import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = Path(__file__).parent / "fixtures"


def run(tmp_path, items):
    f = tmp_path / "e.jsonl"; f.write_text("\n".join(json.dumps(i) for i in items))
    return subprocess.run([sys.executable, str(ROOT / "scripts/validate_evalset.py"), str(f), str(FIX)],
                          capture_output=True, text=True)


GOOD_A = {"id": "A1", "kind": "answerable", "question": "q", "gold_source": "docs/migration.md",
          "gold_quote": "Use `model_dump()` instead of the old name."}
GOOD_T = {"id": "T1", "kind": "trap", "question": "q", "absent_term": "zzz_not_in_docs"}


def test_clean_set_passes(tmp_path):
    assert run(tmp_path, [GOOD_A, GOOD_T]).returncode == 0


def test_non_verbatim_gold_quote_fails(tmp_path):
    bad = {**GOOD_A, "gold_quote": "Use `model_dump()` instead of the previous name."}
    r = run(tmp_path, [bad]); assert r.returncode == 1 and "not verbatim" in r.stdout


def test_trap_whose_term_is_in_the_docs_fails(tmp_path):
    bad = {**GOOD_T, "absent_term": "DeprecationWarning"}
    r = run(tmp_path, [bad]); assert r.returncode == 1 and "IS in the docs" in r.stdout


def test_duplicate_ids_fail(tmp_path):
    assert run(tmp_path, [GOOD_A, GOOD_A]).returncode == 1
