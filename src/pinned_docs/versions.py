"""Detect which version of a library a project uses, and compare it with the pinned docs.

Reads: requirements*.txt, pyproject.toml (PEP 621 and Poetry), uv.lock, poetry.lock, Pipfile.lock, package.json,
package-lock.json, go.mod, Cargo.toml, Cargo.lock, Gemfile.lock. NOT read (not implemented yet): yarn.lock,
pnpm-lock.yaml, pom.xml, build.gradle, composer.json. A resolved lockfile version beats an exact pin, which beats a
range. A range is checked for whether the pinned docs' version could satisfy it; the installed version stays unknown.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:          # Python 3.10
    import tomli as tomllib          # type: ignore

from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import InvalidVersion, Version

RANK = {"resolved": 3, "pinned": 2, "range": 1}


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def _put(out: dict, name: str, version: str, kind: str, source: str) -> None:
    n = norm(name)
    if n not in out or RANK[kind] > RANK[out[n]["kind"]]:
        out[n] = {"name": name, "version": version, "kind": kind, "source": source}


def _pep508(line: str):
    line = line.split("#")[0].split(";")[0].strip()
    m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*(.*)$", line)
    if not m or not m.group(1): return None
    spec = m.group(3).strip()
    if spec.startswith("@"): return None            # direct URL install: no version to read
    return m.group(1), spec


def _add_pep508(out, line, source):
    r = _pep508(line)
    if not r or not r[0]: return
    name, spec = r
    em = re.fullmatch(r"===?\s*([0-9][\w.!+-]*)", spec)
    if em: _put(out, name, em.group(1), "pinned", source)
    else: _put(out, name, spec or "*", "range", source)     # listed without a version means any version is allowed


def _caret_tilde(spec: str) -> str | None:
    """npm / Poetry ranges to a PEP 440 specifier set."""
    spec = spec.strip()
    if spec in ("*", "", "latest"): return ""
    m = re.fullmatch(r"([\^~]?)\s*v?(\d+)(?:\.(\d+|x|\*))?(?:\.(\d+|x|\*))?", spec)
    if not m: return None
    op, ma, mi, pa = m.group(1), int(m.group(2)), m.group(3), m.group(4)
    mi_n = int(mi) if mi and mi.isdigit() else None; pa_n = int(pa) if pa and pa.isdigit() else None
    lo = f"{ma}.{mi_n or 0}.{pa_n or 0}"
    if op == "^":
        if ma > 0 or mi_n is None: hi = f"{ma + 1}.0.0"
        elif mi_n > 0: hi = f"0.{mi_n + 1}.0"
        else: hi = f"0.0.{(pa_n or 0) + 1}"
        return f">={lo},<{hi}"
    if op == "~":
        return f">={lo},<{ma}.{(mi_n or 0) + 1}.0" if mi_n is not None else f">={lo},<{ma + 1}.0.0"
    if mi_n is None: return f">={ma}.0.0,<{ma + 1}.0.0"
    if pa_n is None: return f">={ma}.{mi_n}.0,<{ma}.{mi_n + 1}.0"
    return f"=={lo}"


def detect(project: str | Path) -> dict:
    p = Path(project); out: dict = {}
    for f in list(p.glob("requirements*.txt")) + list(p.glob("constraints*.txt")) + list((p / "requirements").glob("*.txt")):
        for line in f.read_text(errors="ignore").splitlines():
            if line.strip() and not line.lstrip().startswith(("-", "#")): _add_pep508(out, line, f.name)
    f = p / "pyproject.toml"
    if f.exists():
        try: d = tomllib.loads(f.read_text())
        except tomllib.TOMLDecodeError: d = {}
        for line in d.get("project", {}).get("dependencies", []): _add_pep508(out, line, "pyproject.toml")
        for grp in d.get("project", {}).get("optional-dependencies", {}).values():
            for line in grp: _add_pep508(out, line, "pyproject.toml")
        for grp in d.get("dependency-groups", {}).values():
            for line in grp:
                if isinstance(line, str): _add_pep508(out, line, "pyproject.toml")
        poetry = d.get("tool", {}).get("poetry", {})
        tables = [poetry.get("dependencies", {}), poetry.get("dev-dependencies", {})]
        tables += [g.get("dependencies", {}) for g in poetry.get("group", {}).values()]
        for t in tables:
            for name, v in t.items():
                if name.lower() == "python": continue
                spec = v if isinstance(v, str) else (v.get("version") if isinstance(v, dict) else None)
                if spec:
                    em = re.fullmatch(r"=?=?\s*(\d[\w.]*)", spec)
                    _put(out, name, em.group(1) if em else spec, "pinned" if em and em.group(1).count(".") >= 2 else "range", "pyproject.toml")
    for fname in ("uv.lock", "poetry.lock"):
        f = p / fname
        if f.exists():
            try: d = tomllib.loads(f.read_text())
            except tomllib.TOMLDecodeError: continue
            for pk in d.get("package", []):
                if pk.get("name") and pk.get("version"): _put(out, pk["name"], pk["version"], "resolved", fname)
    f = p / "Pipfile.lock"
    if f.exists():
        try: d = json.loads(f.read_text())
        except json.JSONDecodeError: d = {}
        for sec in ("default", "develop"):
            for n, v in d.get(sec, {}).items():
                if isinstance(v, dict) and v.get("version", "").startswith("=="): _put(out, n, v["version"][2:], "resolved", "Pipfile.lock")
    f = p / "package.json"
    if f.exists():
        try: d = json.loads(f.read_text())
        except json.JSONDecodeError: d = {}
        for sec in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
            for n, spec in d.get(sec, {}).items():
                em = re.fullmatch(r"=?\s*(\d+\.\d+\.\d+)", spec)
                _put(out, n, em.group(1) if em else spec, "pinned" if em else "range", "package.json")
    f = p / "package-lock.json"
    if f.exists():
        try: d = json.loads(f.read_text())
        except json.JSONDecodeError: d = {}
        for k, v in d.get("packages", {}).items():
            if k.startswith("node_modules/") and v.get("version"): _put(out, k.split("node_modules/")[-1], v["version"], "resolved", "package-lock.json")
        for k, v in d.get("dependencies", {}).items():
            if isinstance(v, dict) and v.get("version"): _put(out, k, v["version"], "resolved", "package-lock.json")
    f = p / "go.mod"
    if f.exists():
        for line in f.read_text().splitlines():
            m = re.match(r"^\s*(?:require\s+)?([\w./~-]+)\s+(v\d[\w.+-]*)", line)
            if m and not line.strip().startswith(("module", "go ", "//")):
                _put(out, m.group(1), m.group(2).lstrip("v"), "resolved", "go.mod")
                parts = m.group(1).split("/")
                if parts[0] == "github.com" and len(parts) >= 3:      # also findable as owner/repo, which is how a library is registered
                    _put(out, "/".join(parts[1:3]), m.group(2).lstrip("v"), "resolved", "go.mod")
    f = p / "Cargo.lock"
    if f.exists():
        try: d = tomllib.loads(f.read_text())
        except tomllib.TOMLDecodeError: d = {}
        for pk in d.get("package", []):
            if pk.get("name") and pk.get("version"): _put(out, pk["name"], pk["version"], "resolved", "Cargo.lock")
    f = p / "Cargo.toml"
    if f.exists():
        try: d = tomllib.loads(f.read_text())
        except tomllib.TOMLDecodeError: d = {}
        for sec in ("dependencies", "dev-dependencies", "build-dependencies"):
            for n, v in d.get(sec, {}).items():
                spec = v if isinstance(v, str) else (v.get("version") if isinstance(v, dict) else None)
                if spec: _put(out, n, spec, "range", "Cargo.toml")
    f = p / "Gemfile.lock"
    if f.exists():
        for line in f.read_text().splitlines():
            m = re.match(r"^    ([A-Za-z0-9_.-]+) \((\d[\w.]*)\)$", line)
            if m: _put(out, m.group(1), m.group(2), "resolved", "Gemfile.lock")
    return out


def _v(s: str) -> Version | None:
    m = re.search(r"\d+(?:\.\d+)*", s)
    if not m: return None
    try: return Version(m.group(0))
    except InvalidVersion: return None


def compare(found: dict | None, pinned_tag: str) -> dict:
    """Verdict on whether the pinned docs apply to what the project uses. Never guesses: UNKNOWN is a real answer."""
    pv = _v(pinned_tag)
    if found is None:
        return {"verdict": "NOT_LISTED", "detail": "this project's dependency files do not list the library; version unchecked", "blocks": False}
    if pv is None:
        return {"verdict": "UNKNOWN", "detail": f"pinned tag {pinned_tag!r} has no readable version", "blocks": False}
    ver, kind = found["version"], found["kind"]
    if kind == "range":
        spec = ver
        try:
            ss = SpecifierSet(spec) if re.search(r"[<>=!~]", spec) and not re.match(r"^[~^]\d", spec) else None
        except InvalidSpecifier:
            ss = None
        if ss is None:
            conv = _caret_tilde(spec)
            try: ss = SpecifierSet(conv) if conv is not None else None
            except InvalidSpecifier: ss = None
        if ss is None:
            return {"verdict": "UNKNOWN", "detail": f"could not read the version range {spec!r} from {found['source']}", "blocks": False}
        ok = pv in ss or str(pv) in ss
        if ok:
            return {"verdict": "RANGE_OK", "detail": f"{found['source']} allows {spec!r}; the pinned {pinned_tag} is inside it, but your installed version could be any version in the range", "blocks": False}
        return {"verdict": "OUT_OF_RANGE", "detail": f"{found['source']} allows {spec!r}, which does not include the pinned {pinned_tag}", "blocks": True}
    iv = _v(ver)
    if iv is None: return {"verdict": "UNKNOWN", "detail": f"unreadable version {ver!r}", "blocks": False}
    where = f"{found['source']} ({kind}) says {ver}; docs are pinned to {pinned_tag}"
    if iv.release == pv.release or (iv.major, iv.minor, iv.micro) == (pv.major, pv.minor, pv.micro):
        return {"verdict": "MATCH", "detail": where, "blocks": False}
    if (iv.major, iv.minor) == (pv.major, pv.minor):
        return {"verdict": "PATCH_DIFF", "detail": where + "; same major.minor, the docs very likely apply", "blocks": False}
    if iv.major == pv.major:
        return {"verdict": "MINOR_DIFF", "detail": where + "; same major, different minor: features may differ", "blocks": True}
    return {"verdict": "MAJOR_DIFF", "detail": where + "; different major version: the docs probably do not apply", "blocks": True}


def lookup(found_all: dict, names: list[str]) -> dict | None:
    for n in names:
        if n and norm(n) in found_all: return found_all[norm(n)]
    return None


def library_names(lib: dict) -> list[str]:
    """Every name a project might use for this library (registry name without @version, pip name, repo basename)."""
    repo = str(lib.get("repo", "")).rstrip("/").split("/")[-1].removesuffix(".git")
    return [lib["name"].split("@")[0], lib.get("pip"), repo, str(lib.get("repo", ""))]


def version_check(lib: dict, project: str | Path) -> dict:
    """What the project uses vs what the docs are pinned to. Includes the command that would pin the right version."""
    found = lookup(detect(project), library_names(lib))
    if lib.get("pinned_to") == "commit":
        return {"verdict": "UNPINNED_COMMIT", "blocks": False, "found": found, "pinned": lib["tag"],
                "detail": f"these docs are a snapshot of '{lib.get('ref')}' at commit {str(lib.get('commit'))[:7]} ({str(lib.get('commit_date'))[:10]}), not a release, so your version "
                          f"{found['version'] if found else '(not listed)'} cannot be compared with them"}
    vc = compare(found, lib["tag"])
    vc["pinned"] = lib["tag"]; vc["found"] = found
    if vc["verdict"] in ("MINOR_DIFF", "MAJOR_DIFF") and found:
        tag = ("v" if lib["tag"].startswith("v") else "") + found["version"]
        vc["fix"] = f"pinned-docs add {lib.get('repo', '<owner/repo>')} --tag {tag} --name {lib['name'].split('@')[0]}@{found['version']}"
    return vc
