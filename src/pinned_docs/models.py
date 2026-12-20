"""Model adapters. A model is any callable prompt -> str.

ClaudeCLI uses `claude -p` (your logged-in plan). It never reads an API key. It drops every environment
variable whose name ends in _API_KEY from the child's environment, so the API cannot be billed by accident
and `claude -p` falls back to the logged-in plan.
Replay returns recorded replies, keyed by the prompt hash, so tests run offline.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


class ModelError(Exception):
    pass


class ClaudeCLI:
    def __init__(self, model: str | None = None, timeout: int = 180):
        self.model, self.timeout = model, timeout

    def __call__(self, prompt: str) -> str:
        cmd = ["claude", "-p", "--tools", "", "--no-session-persistence", "--output-format", "json"]
        if self.model: cmd += ["--model", self.model]
        env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY")}
        try:
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=self.timeout, env=env)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise ModelError(f"claude -p failed to run: {e}")
        if r.returncode != 0:
            raise ModelError(f"claude -p exit {r.returncode}: {r.stderr.strip()[:300]}")
        try:
            data = json.loads(r.stdout)
            if data.get("is_error"): raise ModelError(f"claude -p error: {str(data.get('result'))[:300]}")
            self.last_meta = {k: data.get(k) for k in ("model", "session_id", "duration_ms", "total_cost_usd") if k in data}
            return data["result"]
        except (json.JSONDecodeError, KeyError) as e:
            raise ModelError(f"unexpected claude -p output: {e}")


class Replay:
    """recordings: {prompt_sha: reply}. Unknown prompt -> error, never a guess."""
    def __init__(self, path: str | Path):
        self.rec = json.loads(Path(path).read_text())

    def __call__(self, prompt: str) -> str:
        from .contract import sha
        k = sha(prompt)
        if k not in self.rec: raise ModelError(f"no recording for prompt {k}")
        return self.rec[k]
