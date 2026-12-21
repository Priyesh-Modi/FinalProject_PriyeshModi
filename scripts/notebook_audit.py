#!/usr/bin/env python3
"""Does the notebook-to-text conversion lose or invent anything? For every .ipynb in a registered library's docs folder, parse the
RAW JSON separately and check that every non-empty source line of every markdown and code cell is present in the converted text,
and that no notebook output text leaked in. usage: notebook_audit.py LIBRARY [--out reports/notebook_audit.json]"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import ipynb_to_text

lib = sys.argv[1]
L = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}[lib]
base = ROOT / "data/snapshots" / lib / L["docs"]
n = unreadable = lines = missing = leaked = out_lines = 0; examples = []
for r, _, fs in os.walk(base):
    for f in sorted(fs):
        if not f.endswith(".ipynb"): continue
        n += 1; raw = open(os.path.join(r, f), encoding="utf-8", errors="replace").read(); text = ipynb_to_text(raw)
        if text is None: unreadable += 1; continue
        nb = json.loads(raw); cells = nb.get("cells") or []
        for c in cells:
            src = c.get("source", ""); src = "".join(src) if isinstance(src, list) else src
            for line in src.splitlines():
                if not line.strip(): continue
                lines += 1
                if line.rstrip() not in text:
                    missing += 1
                    if len(examples) < 5: examples.append((f, line[:80]))
            for o in c.get("outputs", []) if c.get("cell_type") == "code" else []:
                for t in (o.get("text") if isinstance(o.get("text"), list) else [o.get("text") or ""]):
                    for line in str(t).splitlines():
                        s = line.strip()
                        if len(s) > 25 and s not in "".join(x for x in (c.get("source") if isinstance(c.get("source"), list) else [c.get("source", "")])):
                            out_lines += 1; leaked += (s in text)
rep = {"library": lib, "notebooks": n, "unreadable": unreadable, "source_lines_checked": lines, "source_lines_missing_from_text": missing,
       "output_lines_checked": out_lines, "output_lines_found_in_text": leaked, "missing_examples": examples}
(ROOT / "reports/notebook_audit.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))
log_run(f"scripts/notebook_audit.py {lib}", f"{n} notebooks, {unreadable} unreadable; {lines} source lines checked, {missing} missing; {out_lines} output lines checked, {leaked} leaked into the text")
sys.exit(1 if missing or leaked else 0)
