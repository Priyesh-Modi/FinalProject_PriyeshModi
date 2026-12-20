import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNERS = ["run_eval", "mutation_check", "break_live", "code_check_eval", "anchor_eval", "retrieval_check",
           "validate_evalset", "fetch_snapshots", "run_all", "ethics_gate", "plausibility_audit"]


def test_every_runner_script_writes_a_run_log_row():
    missing = [r for r in RUNNERS if not re.search(r"log_run\(|RUN_LOG\.md", (ROOT / f"scripts/{r}.py").read_text())]
    assert not missing, f"runner scripts that do not log: {missing}"


def test_log_run_appends_one_row(tmp_path):
    from pinned_docs.runlog import log_run
    f = tmp_path / "RUN_LOG.md"; log_run("cmd x", "result y", f)
    assert re.match(r"\| \d{4}-\d\d-\d\dT[\d:]+ \| `cmd x` \| result y \|\n", f.read_text())


def test_recipe_and_card_match_the_code():
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_pair
    bad = [(n, d) for n, ok, d in check_pair.run() if not ok]
    assert not bad, bad
