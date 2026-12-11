"""Convert one Auto Ontology Ossie export to OntologyBench's EOB layout and validate it, exactly as the official
auto_ontology method does (harness/eob_t1/methods/auto_ontology.py step 4 + agent_cli.validate).

    python convert_unit.py <run dir> <dataset> <unit> <author>

<run dir> holds input/tables.json and raw/ (ossie/, build.json). Writes <run dir>/eob/ and <run dir>/result.json.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from eob_t1.convert.ossie_to_eob import convert

HARNESS = Path(__file__).resolve().parents[1] / "vendor" / "OntologyBench" / "harness"
FORMAT_DIR = HARNESS / "guide"
OSSIE_DIR = FORMAT_DIR / "ossie"


def validate(eob: Path, unit: str) -> tuple[str, dict]:
    check = subprocess.run([sys.executable, str(FORMAT_DIR / "check_eob.py"), str(eob), unit], capture_output=True,
                           text=True)
    ossie = {}
    for kind, schema in (("semantic_model", None), ("ontology", "ontology/ontology.json"),
                         ("mapping", "ontology/mapping.json")):
        argv = [sys.executable, str(OSSIE_DIR / "validation" / "validate.py")]
        argv += (["--schema", str(OSSIE_DIR / schema)] if schema else []) + [str(eob / f"{unit}.{kind}.yaml")]
        done = subprocess.run(argv, capture_output=True, text=True)
        ossie[kind] = "PASSED" if "Validation PASSED" in done.stdout else \
            [l for l in done.stdout.splitlines() if l.strip().startswith("[")][:5]
    return (check.stdout.strip().splitlines() or [""])[-1], ossie


def main() -> None:
    run, dataset, unit, author = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
    raw, ossie = run / "raw", run / "raw" / "ossie"
    found = {k: next(iter(sorted(ossie.glob(f"*{k}*.yaml"))), None) for k in ("semantic", "ontology", "mapping")}
    if not all(found.values()):
        result = {"status": "failed", "detail": f"export incomplete: {sorted(p.name for p in ossie.glob('*'))}"}
    else:
        imported = json.loads((run / "input" / "tables.json").read_text())
        sources = {table: {"source_kind": "table", "raw": {"path": rel, "table": table},
                           "parse": {"loader": "duckdb default (naive import)"}}
                   for rel, table in imported["tables"].items()}
        report = convert(found["semantic"], found["ontology"], found["mapping"], run / "eob", unit, dataset, unit,
                         author, sources=sources)
        build = json.loads((raw / "build.json").read_text())
        check, oss = validate(run / "eob", unit)
        ok = all(v == "PASSED" for v in oss.values()) and check.endswith(" 0 errors")
        result = {"status": "ok" if ok else "format_error", "check_eob": check, "ossie": oss,
                  "tables_compiled": build.get("tables_compiled"), "compile_error": build.get("compile_error"),
                  "llm_usage": build.get("llm_usage"), "timings": build.get("timings"),
                  "input_tables": imported, "convert": {k: v for k, v in report.items() if k != "sources"}}
    (run / "result.json").write_text(json.dumps(result, indent=1, default=str))
    print("CONVERT", result["status"], result.get("check_eob", result.get("detail")))


if __name__ == "__main__":
    main()
