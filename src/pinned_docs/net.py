"""One small HTTP GET helper. Certificate checking is NEVER disabled.

Some Python installs (notably python.org builds on macOS) cannot verify HTTPS certificates; for those, the request is
retried through `curl`, which uses the operating system's trust store. A failed lookup is reported as a failure
(NetError), never as "not found": the two mean different things and were being confused.
"""
from __future__ import annotations

import json
import ssl
import subprocess
import urllib.error
import urllib.request


class NetError(Exception):
    pass


class NotFound(NetError):
    """The server answered 404: the thing does not exist (this is an answer, not a failure)."""


def get_text(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "pinned-docs"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 404: raise NotFound(url)
        raise NetError(f"HTTP {e.code} from {url}")
    except (urllib.error.URLError, ssl.SSLError, OSError) as e:
        reason = getattr(e, "reason", e)
        if not isinstance(reason, ssl.SSLError) and "CERTIFICATE_VERIFY_FAILED" not in str(e):
            raise NetError(f"cannot reach {url}: {reason}")
    # certificate problem in this Python: ask curl (system trust store); verification stays ON
    try:
        r = subprocess.run(["curl", "-sS", "-L", "--max-time", str(timeout), "-w", "\n%{http_code}", "-A", "pinned-docs", url],
                           capture_output=True, text=True, timeout=timeout + 5)
    except (OSError, subprocess.SubprocessError) as e:
        raise NetError(f"this Python cannot verify HTTPS certificates and curl is unavailable: {e}")
    if r.returncode:
        raise NetError(f"cannot reach {url} (curl: {r.stderr.strip()[:120]})")
    body, _, code = r.stdout.rpartition("\n")
    if code == "404": raise NotFound(url)
    if not code.startswith("2"): raise NetError(f"HTTP {code} from {url}")
    return body


def get_json(url: str, timeout: int = 15):
    try:
        return json.loads(get_text(url, timeout))
    except json.JSONDecodeError:
        raise NetError(f"{url} did not return JSON")
