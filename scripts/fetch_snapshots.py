#!/usr/bin/env python3
"""Resolve each library's latest stable release tag, sparse-clone only its docs folder,
and write data/libraries.lock.json (repo, tag, commit, docs path, manifest).
Clones go to data/snapshots/ (gitignored). Needs network + git.

usage: fetch_snapshots.py [--registry data/libraries.json] [--only name,name]
"""
import argparse, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.snapshot import manifest, SnapshotError
from pinned_docs.runlog import log_run

STABLE = re.compile(r"^refs/tags/(?:v|rel_)?(\d+(?:[._]\d+)+)$")  # no rc/a/b/dev suffixes

def run(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, timeout=900, **k)

def latest_tag(repo):
    out = run("git", "ls-remote", "--tags", f"https://github.com/{repo}.git")
    if out.returncode: raise RuntimeError(out.stderr.strip()[:200])
    best = None
    for line in out.stdout.splitlines():
        ref = line.split("\t")[1]
        if ref.endswith("^{}"): ref = ref[:-3]
        m = STABLE.match(ref)
        if m:
            key = tuple(int(x) for x in re.split(r"[._]", m.group(1)))
            if best is None or key > best[0]: best = (key, ref[len("refs/tags/"):])
    if not best: raise RuntimeError("no stable release tag found")
    return best[1]

def fetch(lib):
    name = lib["name"]; dest = ROOT / "data/snapshots" / name
    try:
        tag = lib.get("tag") or latest_tag(lib["repo"])
        if not dest.exists():
            r = run("git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse",
                    "--branch", tag, f"https://github.com/{lib['repo']}.git", str(dest))
            if r.returncode: raise RuntimeError(r.stderr.strip()[:200])
            r = run("git", "-C", str(dest), "sparse-checkout", "set", lib["docs"])
            if r.returncode: raise RuntimeError(r.stderr.strip()[:200])
        m = manifest(dest, lib["docs"], tuple(lib.get("suffixes", [".md", ".mdx", ".rst"])))
        # plausibility: a "successful" clone with almost no text is a config error, not a result
        status = "ok" if m["pages"] >= 5 and m["words"] >= 5000 else "suspect_small"
        return {**lib, "tag": tag, "status": status, "manifest": m}
    except (RuntimeError, SnapshotError, subprocess.SubprocessError) as e:
        return {**lib, "status": "error", "error": str(e)}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--registry", default=str(ROOT / "data/libraries.json"))
    ap.add_argument("--only"); a = ap.parse_args()
    libs = json.load(open(a.registry))["libraries"]
    if a.only: libs = [l for l in libs if l["name"] in a.only.split(",")]
    with ThreadPoolExecutor(5) as ex: res = list(ex.map(fetch, libs))
    out = ROOT / "data/libraries.lock.json"
    out.write_text(json.dumps({"libraries": res}, indent=2))
    for r in res:
        print(f"{r['name']:14} {r['status']:5} {r.get('tag',''):10}",
              (f"pages={r['manifest']['pages']} words={r['manifest']['words']}" if r['status']!='error' else r['error']))
    log_run("scripts/fetch_snapshots.py " + " ".join(sys.argv[1:]), f"{len(res)} libraries: " + ", ".join(f"{k}={v}" for k, v in __import__("collections").Counter(r["status"] for r in res).items()) + "; `data/libraries.lock.json`")
    return 0 if all(r["status"] == "ok" for r in res) else 1
if __name__ == "__main__": sys.exit(main())
