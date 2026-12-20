"""Run a model-written snippet against the PINNED library version and report what happened.

Isolation, in order of strength: (1) on macOS, `sandbox-exec` with an allowlist profile: no network,
file writes only inside the run's own temp dir, file reads only for the interpreter, the venv and that temp
dir (this stopped every bypass in reports/break/1_guard_bypass.txt); (2) a static guard (a speed bump:
all five of those bypasses passed it); (3) temp cwd, stripped env, timeout. With no OS sandbox, only (2)(3)
apply, and callers must opt in explicitly.

What a pass means: the snippet ran to completion under the pinned version with
DeprecationWarning treated as an error. It does NOT mean the snippet answers the question
or is correct. This is NOT a sandbox: a static guard refuses obviously dangerous snippets,
and the run uses a throwaway venv, a temp working directory, a stripped environment and a
timeout, but code that gets past the guard runs as you. Use a container for untrusted input.

Statuses: CODE_OK | CODE_ERROR | CODE_DEPRECATION | CODE_INCOMPLETE (NameError: a doc fragment
that never defines what it uses) | CODE_MISSING_DEPENDENCY (needs a package other than the pinned library)
| CODE_TIMEOUT | CODE_UNSAFE | CODE_NOT_RUN
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DENY_MODULES = {"subprocess", "socket", "shutil", "ctypes", "requests", "urllib", "http", "ftplib",
                "smtplib", "telnetlib", "multiprocessing", "pty", "signal", "webbrowser", "httpx",
                "aiohttp", "uvicorn", "gunicorn", "socketserver", "xmlrpc", "tkinter"}
DENY_CALLS = {"eval", "exec", "compile", "__import__", "open", "input", "breakpoint"}
DENY_OS = {"system", "popen", "remove", "unlink", "rmdir", "removedirs", "rename", "replace", "kill",
           "fork", "execv", "execl", "execve", "spawnl", "spawnv", "chmod", "chown", "truncate", "putenv"}
DENY_ATTR_CALLS = {"run", "serve_forever", "run_app", "listen", "start_server", "unlink", "rmtree",
                   "write_text", "write_bytes", "mkdir", "touch"}   # .run() allowed only on asyncio
_DEPR = re.compile(r"(Deprecat\w*Warning|DeprecatedSince\d+)")
MAX_OUT = 4000


def unsafe_reason(code: str, allow: frozenset = frozenset()) -> str | None:
    """Static guard. Returns why a snippet is refused, or None. A guard, not a sandbox. `allow`: module names exempt from the module deny list."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return f"SYNTAX:{e.msg}"
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in DENY_MODULES - allow: return f"imports {a.name}"
        elif isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[0] in DENY_MODULES - allow:
            return f"imports from {n.module}"
        elif isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and f.id in DENY_CALLS: return f"calls {f.id}()"
            if isinstance(f, ast.Attribute):
                if isinstance(f.value, ast.Name) and f.value.id == "os" and f.attr in DENY_OS:
                    return f"calls os.{f.attr}()"
                if f.attr in DENY_ATTR_CALLS and not (isinstance(f.value, ast.Name) and f.value.id == "asyncio"):
                    return f"calls .{f.attr}()"
    return None


def sandbox_available() -> bool:
    return sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").exists()


def _profile(tmp: str, python: Path) -> str:
    """macOS sandbox profile: deny network, deny all writes except `tmp`, deny reads except an allowlist."""
    venv_dir = python.parent.parent
    reads = ["/Library/Frameworks/Python.framework", "/System", "/usr", "/bin", "/Library/Preferences",
             "/private/var/db", "/dev", "/private/etc", str(venv_dir), tmp]
    cfg = venv_dir / "pyvenv.cfg"
    if cfg.exists():  # base interpreter of the venv (e.g. homebrew or python.org), so the stdlib is readable
        for line in cfg.read_text().splitlines():
            if line.startswith("home"):
                reads.append(str(Path(line.split("=", 1)[1].strip()).resolve().parent))
    q = lambda p: '(subpath "%s")' % os.path.realpath(p).replace('"', "")
    return ("(version 1)\n(allow default)\n(deny network*)\n(deny file-write*)\n"
            f'(allow file-write* {q(tmp)} (literal "/dev/null"))\n'
            '(deny file-read-data)\n(allow file-read-data (literal "/") ' + " ".join(q(r) for r in reads) + ")\n")


def venv_python(pip_spec: str, root: Path) -> Path:
    """Create (once) a venv with exactly `pip_spec` installed; return its python. Needs network the first time."""
    d = root / re.sub(r"[^A-Za-z0-9_.=-]", "_", pip_spec)
    py = d / "bin" / "python"
    if py.exists(): return py
    subprocess.run([sys.executable, "-m", "venv", str(d)], check=True, capture_output=True, timeout=300)
    r = subprocess.run([str(py), "-m", "pip", "install", "-q", pip_spec], capture_output=True, text=True, timeout=900)
    if r.returncode:
        raise RuntimeError(f"pip install {pip_spec} failed: {r.stderr.strip()[-300:]}")
    return py


def run_snippet(code: str, python: str | Path, timeout: int = 30, lib_module: str | None = None,
                sandbox: str = "auto") -> dict:
    """sandbox: "auto" (use the OS sandbox if present), "require" (refuse to run without one), "off"."""
    # The library under test may itself be on the module deny list (requests, httpx, aiohttp, uvicorn open connections). Importing it is allowed
    # ONLY when the OS sandbox is active, because that sandbox denies all network; without it the static guard stays as strict as before.
    use_sb = sandbox != "off" and sandbox_available()
    why = unsafe_reason(code, frozenset({lib_module}) if (use_sb and lib_module) else frozenset())
    if why and why.startswith("SYNTAX:"):
        return {"status": "CODE_ERROR", "detail": "SyntaxError: " + why[7:], "stdout": "", "stderr": ""}
    if why:
        return {"status": "CODE_UNSAFE", "detail": f"not run: {why}", "stdout": "", "stderr": ""}
    if sandbox == "require" and not use_sb:
        return {"status": "CODE_NOT_RUN", "detail": "no OS sandbox available on this machine; pass --allow-unsandboxed to run with the static guard only",
                "stdout": "", "stderr": "", "sandboxed": False}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        f = Path(tmp) / "snippet.py"; f.write_text(code)
        env = {"PATH": "/usr/bin:/bin", "HOME": tmp, "PYTHONDONTWRITEBYTECODE": "1"}  # no API keys, no user config
        try:
            cmd = [str(python), "-I", "-W", "error::DeprecationWarning", "-W", "error::PendingDeprecationWarning", str(f)]
            if use_sb:
                prof = Path(tmp).parent / (Path(tmp).name + ".sb")   # outside tmp: the snippet cannot read or edit it
                prof.write_text(_profile(tmp, Path(python)))
                cmd = ["/usr/bin/sandbox-exec", "-f", str(prof)] + cmd
            r = subprocess.run(cmd,
                               cwd=tmp, env=env, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"status": "CODE_TIMEOUT", "detail": f"no exit within {timeout}s", "stdout": "", "stderr": "", "sandboxed": use_sb}
        finally:
            if use_sb: (Path(tmp).parent / (Path(tmp).name + ".sb")).unlink(missing_ok=True)
    out, err = r.stdout[-MAX_OUT:], r.stderr[-MAX_OUT:]
    if r.returncode == 0:
        return {"status": "CODE_OK", "detail": "exited 0 with DeprecationWarning as error", "stdout": out, "stderr": err, "sandboxed": use_sb}
    last = (err.strip().splitlines() or [""])[-1]
    st = "CODE_DEPRECATION" if _DEPR.search(last) else "CODE_ERROR"
    if st == "CODE_ERROR" and last.startswith("NameError"):
        st = "CODE_INCOMPLETE"
    m = re.match(r"ModuleNotFoundError: No module named '([^']+)'", last)
    # a missing module under the library's OWN name is a made-up import (a real error); any other is a dependency
    if st == "CODE_ERROR" and m and lib_module and m.group(1).split(".")[0] != lib_module:
        st = "CODE_MISSING_DEPENDENCY"
    return {"status": st, "detail": last[:300], "stdout": out, "stderr": err, "sandboxed": use_sb}


def pip_version(tag: str) -> str | None:
    """The release number inside a tag: 'v2.14.1' -> '2.14.1', 'rel_2_1_10' -> '2.1.10'. None if there is none."""
    m = re.fullmatch(r"rel_(\d+(?:_\d+)*)", tag)
    if m: return m.group(1).replace("_", ".")
    m = re.search(r"\d+(?:\.\d+)+", tag) or re.search(r"\d+", tag)
    return m.group(0) if m else None


def pip_spec(lib: dict) -> str | None:
    """pip requirement for the pinned tag, or None when this library has no pip mapping yet (or the tag holds no version)."""
    v = pip_version(lib["tag"]) if lib.get("pip") else None
    return f"{lib['pip']}=={v}" if v else None
