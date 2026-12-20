"""Append one row to RUN_LOG.md. Every runner script calls this, so no run goes unrecorded."""
from __future__ import annotations

import datetime
import os
from pathlib import Path

LOG = Path(__file__).resolve().parents[2] / "RUN_LOG.md"


def _scrub(text: str) -> str:
    """Never write the repo path or the home directory (which holds a username) into the log."""
    return text.replace(str(LOG.parent), ".").replace(str(Path.home()), "~")


def log_run(command: str, result: str, path: Path | None = None) -> None:
    if os.environ.get("PINNED_NO_RUNLOG") == "1" and path is None:   # set by tests/conftest.py
        return
    command, result = _scrub(command), _scrub(result)
    row = f"| {datetime.datetime.now().isoformat(timespec='seconds')} | `{command}` | {result} |\n"
    with open(path or LOG, "a") as f:
        f.write(row)
