"""Turn the hosted Auto Ontology app's Apache Ossie exports (runs/hosted/exports/obench_<unit>.zip) into the T1 run
layout (runs/t1/runs/<cfg>/<dataset>-<unit>/{input,raw/ossie,raw/build.json}) so convert_unit.py and the official
scorer treat them exactly like a local build. Host-side, stdlib only.

    python bench/hosted_convert.py [cfg]      # default cfg: auto_ontology-hostedsonnet
"""
from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = sys.argv[1] if len(sys.argv) > 1 else "auto_ontology-hostedsonnet"
MODEL = "anthropic/claude-sonnet-5.5 via OpenRouter (hosted app)"

for unit_dir in sorted((ROOT / "runs" / "hosted").glob("*-*")):
    if unit_dir.name == "exports" or not (unit_dir / "input" / "tables.json").exists():
        continue
    dataset, unit = next((p, unit_dir.name[len(p) + 1:]) for p in ("bi-bench", "fdabench", "relbench", "kramabench")
                         if unit_dir.name.startswith(p + "-"))
    export = ROOT / "runs" / "hosted" / "exports" / f"obench_{unit.lower()}.zip"
    out = ROOT / "runs" / "t1" / "runs" / CFG / unit_dir.name
    if out.exists():
        shutil.rmtree(out)
    (out / "raw" / "ossie").mkdir(parents=True)
    shutil.copytree(unit_dir / "input", out / "input", ignore=shutil.ignore_patterns("*.duckdb"))
    with zipfile.ZipFile(export) as z:
        z.extractall(out / "raw" / "ossie")
        files = z.namelist()
    tables = len(json.loads((out / "input" / "tables.json").read_text())["tables"])
    (out / "raw" / "build.json").write_text(json.dumps({
        "database": f"obench_{unit.lower()}", "tables_compiled": tables, "compile_error": None, "files": files,
        "table_filter": "inactive", "timings": None, "llm_usage": None,
        "models": {"REASONING_MODEL": MODEL, "NON_REASONING_MODEL": MODEL, "EMBED_MODEL": "cohere/embed-5-pro"},
        "ao_commit": "hosted app (GenAI Protos fork), compile run 312 on 2026-12-11",
        "source": str(export.relative_to(ROOT))}, indent=1))
    print(CFG, dataset, unit, files)
