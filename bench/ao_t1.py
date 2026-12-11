"""Build NVIDIA Auto Ontology ontologies for the pilot units with each builder model, in OntologyBench's T1 layout.

    python bench/ao_t1.py [--configs auto_ontology-sonnet auto_ontology-gpt] [--units 280113507 ...] [--force]

Per (config, unit), mirroring the official harness/eob_t1/methods/auto_ontology.py:
  1. official lake_to_duckdb.py: naive DuckDB import of the masked lake unit (no keys, no comments, no history)
  2. ao.py build: ingest -> semantic compilation -> Ossie export, in the pinned Auto Ontology image
  3. bench/convert_unit.py: official ossie_to_eob converter + check_eob + Apache Ossie validator
Output: runs/t1/runs/<config>/<dataset>-<unit>/{input,raw,eob,result.json} and runs/t1/summary.csv
(the format the T2 runner reads for pred:<config>).

Deviation from the official method, recorded in the write-up: no bubblewrap sandbox / allowlist proxy (the build
runs in a Docker container), and embedding/rerank use NVIDIA's hosted Nemotron endpoints instead of self-hosted
copies of the same models.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T1 = ROOT / "runs" / "t1"
LAKE = ROOT / "data" / "eob-lake"
HARNESS = ROOT / "vendor" / "OntologyBench" / "harness"


def docker_path(p: Path) -> str:
    return str(p.resolve())


def ao_image() -> str:
    sha = subprocess.run(["git", "-C", str(ROOT / "vendor" / "auto-ontology"), "rev-parse", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    return f"auto-ontology:poc-{sha[:8]}"


def build_one(cfg: str, profile: str, dataset: str, unit: str, force: bool) -> dict:
    out = T1 / "runs" / cfg / f"{dataset}-{unit}"
    if (out / "result.json").exists() and not force:
        return json.loads((out / "result.json").read_text())
    inp, raw = out / "input", out / "raw"
    inp.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    name = unit.replace("-", "_")
    # 1. naive import (official script), inside the Auto Ontology image, which has duckdb and pandas
    subprocess.run(["docker", "run", "--rm", "--entrypoint", "python",
                    "-v", f"{docker_path(LAKE / dataset / unit)}:/lake:ro",
                    "-v", f"{docker_path(HARNESS / 'eob_t1' / 'methods')}:/h:ro",
                    "-v", f"{docker_path(inp)}:/input", "--user", "0",
                    ao_image(), "/h/lake_to_duckdb.py", "/lake", f"/input/{name}.duckdb", "/input/tables.json"],
                   check=True)
    # 2. Auto Ontology build
    run = f"{cfg}-{dataset}-{unit}".lower().replace("_", "-")
    done = subprocess.run([sys.executable, str(ROOT / "ao.py"), "build", "--profile", profile,
                           "--source", f"duckdb:{inp / (name + '.duckdb')}", "--run", run, "--out", str(raw)])
    if done.returncode != 0 or not (raw / "build.json").exists():
        result = {"status": "failed", "detail": f"ao build exit {done.returncode}; see {raw / 'auto-ontology.log'}"}
        (out / "result.json").write_text(json.dumps(result, indent=1))
        return result
    # 3. convert + validate (official code) in the bench image
    model = json.loads((raw / "build.json").read_text())["models"]["REASONING_MODEL"].removeprefix("openai/")
    subprocess.run(["docker", "run", "--rm", "-v", f"{docker_path(ROOT)}:/poc", "obench:poc",
                    "python", "/poc/bench/convert_unit.py", f"/poc/runs/t1/runs/{cfg}/{dataset}-{unit}", dataset, unit,
                    f"auto_ontology:{model}"], check=True)
    return json.loads((out / "result.json").read_text())


def write_summary() -> None:
    rows = []
    for res in sorted(T1.glob("runs/*/*/result.json")):
        run_dir = res.parent
        cfg = run_dir.parent.name
        method, model = cfg.split("-", 1)
        dataset = next(d for d in ("bi-bench", "fdabench", "relbench", "kramabench")
                       if run_dir.name.startswith(d + "-"))
        unit = run_dir.name[len(dataset) + 1:]
        r = json.loads(res.read_text())
        rows.append({"method": method, "model": model, "dataset": dataset, "unit": unit, "status": r["status"],
                     "audit_clean": "", "eob_dir": "eob" if (run_dir / "eob").is_dir() else "",
                     "check_eob": r.get("check_eob", r.get("detail", ""))})
    with open(T1 / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["method", "model", "dataset", "unit", "status", "audit_clean", "eob_dir",
                                          "check_eob"])
        w.writeheader()
        w.writerows(rows)
    print(f"summary.csv: {len(rows)} runs")


def main() -> None:
    pilot = json.loads((ROOT / "bench" / "pilot.json").read_text())
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", default=list(pilot["ao_configs"]))
    ap.add_argument("--units", nargs="+")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    for cfg in args.configs:
        for dataset, unit in pilot["units"]:
            if args.units and unit not in args.units:
                continue
            r = build_one(cfg, pilot["ao_configs"].get(cfg) or cfg.split("-", 1)[1], dataset, unit, args.force)
            print(f"== {cfg} {dataset}/{unit}: {r['status']} {r.get('check_eob', r.get('detail', ''))}")
            write_summary()


if __name__ == "__main__":
    main()
