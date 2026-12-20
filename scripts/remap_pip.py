#!/usr/bin/env python3
"""Give the registered PYTHON libraries a `pip` mapping, so `--run-code` can build a venv at the pinned version.
Only libraries on the list below are tried (a name match alone is not evidence: `cobra` exists on PyPI and is not the Go library).
A mapping is written only if PyPI really has that package at the pinned version. Writes data/libraries.json and libraries.lock.json."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.onboard import _pypi_name
PYTHON = {  # registry name -> PyPI names to try (my list; the version check below is what decides)
    "requests": ["requests"], "click": ["click"], "django": ["django"], "fastapi": ["fastapi"], "typer": ["typer"], "pandas": ["pandas"],
    "numpy": ["numpy"], "scipy": ["scipy"], "scikit-learn": ["scikit-learn"], "matplotlib": ["matplotlib"], "sqlalchemy": ["sqlalchemy"],
    "pytest": ["pytest"], "httpx": ["httpx"], "starlette": ["starlette"], "uvicorn": ["uvicorn"], "celery": ["celery"], "black": ["black"],
    "attrs": ["attrs"], "aiohttp": ["aiohttp"], "sphinx": ["sphinx"], "rich": ["rich"], "transformers": ["transformers"], "tornado": ["tornado"],
    "jinja": ["jinja2"], "poetry": ["poetry"], "pip": ["pip"], "django-rest-framework": ["djangorestframework"], "werkzeug": ["werkzeug"],
    "werkzeug@2.3.8": ["werkzeug"], "pydantic@2.0.1": ["pydantic"], "pydantic": ["pydantic"], "flask": ["flask"]}
TAGS = {l["name"]: l["tag"] for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
out = {}
for f in ("libraries.json", "libraries.lock.json"):
    reg = json.load(open(ROOT / "data" / f))
    for l in reg["libraries"]:
        if l["name"] not in PYTHON or l.get("pip"): continue
        if l["name"] in out: name, why = (out[l["name"]] if out[l["name"]] in PYTHON[l["name"]] else None), out[l["name"]]
        else: name, why = _pypi_name(PYTHON[l["name"]], TAGS[l["name"]])
        out[l["name"]] = name or why
        if name: l["pip"] = name
    json.dump(reg, open(ROOT / "data" / f, "w"), indent=1 if f == "libraries.json" else 2)
json.dump(out, open(ROOT / "reports/pip_remap.json", "w"), indent=1)
mapped = [k for k, v in out.items() if v in {n for ns in PYTHON.values() for n in ns}]
print(f"mapped {len(mapped)} of {len(out)} tried"); [print("  NOT mapped:", k, "->", v) for k, v in out.items() if k not in mapped]
