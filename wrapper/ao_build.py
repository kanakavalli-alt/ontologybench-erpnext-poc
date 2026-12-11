"""Headless NVIDIA Auto Ontology build: ingest -> semantic compilation -> Ossie export.

Runs inside the auto-ontology image (python /wrapper/ao_build.py ...). Adapted from OntologyBench's
harness/eob_t1/methods/ao_driver.py (Apache Ossie export, token counting, `openai/` prefix strip), extended to
read any source Auto Ontology supports (PostgreSQL for ERPNext, DuckDB for OntologyBench lake units) and to
restrict the tables with a regex.

    python ao_build.py --source <connection string> --out <dir> [--allow REGEX] [--deny REGEX]

The source is only read. For PostgreSQL use a SELECT-only login (ao_erp_reader for ERPNext).
"""
from __future__ import annotations

import argparse
import io
import json
import logging
import os
import re
import threading
import time
import zipfile
from pathlib import Path

USAGE = {"calls": 0, "errors": 0, "input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0}
_lock = threading.Lock()


def _guard_duckdb() -> None:
    """Model-written SQL must not read files outside the DuckDB database or reach the network."""
    try:
        import duckdb
    except ImportError:
        return
    connect = duckdb.connect

    def guarded(database=":memory:", read_only=False, config=None, **kwargs):
        config = dict(config or {})
        config["enable_external_access"] = False
        config.setdefault("autoinstall_known_extensions", False)
        config.setdefault("autoload_known_extensions", False)
        return connect(database=database, read_only=read_only, config=config, **kwargs)

    duckdb.connect = guarded


def _patch_llm_client() -> None:
    """Auto Ontology routes `openai/<model>` through ChatOpenAI but sends the prefixed id; OpenAI-compatible
    endpoints want the bare id. Also count calls and tokens (Auto Ontology does not record them)."""
    from langchain_core.callbacks import BaseCallbackHandler
    from auto_ontology.utils import llm_invoke

    class Counter(BaseCallbackHandler):
        def on_llm_end(self, response, **kwargs):
            with _lock:
                USAGE["calls"] += 1
                for gens in response.generations:
                    for gen in gens:
                        meta = getattr(getattr(gen, "message", None), "usage_metadata", None) or {}
                        USAGE["input_tokens"] += meta.get("input_tokens", 0)
                        USAGE["output_tokens"] += meta.get("output_tokens", 0)
                        USAGE["reasoning_tokens"] += (meta.get("output_token_details") or {}).get("reasoning", 0)

        def on_llm_error(self, error, **kwargs):
            with _lock:
                USAGE["errors"] += 1

    build = llm_invoke._build_client

    def _build(*, model, **kwargs):
        client = build(model=model, **kwargs)
        if model.startswith("openai/"):
            client.model_name = model.removeprefix("openai/")
        client.callbacks = [Counter()]
        return client

    llm_invoke._build_client = _build


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="connection string, e.g. postgresql://... or duckdb:///x.duckdb")
    ap.add_argument("--out", required=True)
    ap.add_argument("--allow", help="regex of table names to keep")
    ap.add_argument("--deny", help="regex of table names to drop")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s: %(message)s",
                        handlers=[logging.FileHandler(out / "auto-ontology.log"), logging.StreamHandler()])
    _guard_duckdb()
    _patch_llm_client()

    from auto_ontology.catalog.table_filter import TableFilter
    from auto_ontology.connectors.registry import create_connector
    from auto_ontology.ingestion_service.ingest import run_ingest
    from auto_ontology.semantic.compile import run_semantic_compilation
    from auto_ontology.server.model_interchange.schemas import ExportRequest, ModelFormat
    from auto_ontology.server.model_interchange.service import export_model, export_ossie_documents
    from auto_ontology.utils.llm_invoke import get_llm_client

    # Fail fast when the chat endpoint does not answer, instead of compiling without it.
    get_llm_client(max_tokens=64).invoke("Reply with: OK")

    tf = TableFilter(allow=re.compile(args.allow) if args.allow else None,
                     deny=re.compile(args.deny) if args.deny else None)
    timings: dict[str, float] = {}
    t0 = time.monotonic()
    connector = create_connector(args.source, table_filter=tf)
    database = connector.database_name
    run_ingest(connector)
    timings["ingest_s"] = round(time.monotonic() - t0, 1)
    error = None
    try:
        tables = run_semantic_compilation(database)
    except Exception as exc:  # TableCompilationError: some tables failed, the rest compiled; still export
        error, tables = repr(exc)[:2000], getattr(exc, "compiled", None)
    timings["compile_s"] = round(time.monotonic() - t0 - timings["ingest_s"], 1)

    request = ExportRequest(databases=[], format=ModelFormat.OSSIE, include_ontology=True)
    with zipfile.ZipFile(io.BytesIO(export_ossie_documents(request))) as archive:
        names = archive.namelist()
        archive.extractall(out / "ossie")
    (out / "auto-ontology-model.yaml").write_text(export_model(ExportRequest(databases=[])))
    meta = {
        "database": database, "tables_compiled": tables, "compile_error": error, "files": names,
        "table_filter": tf.describe(), "timings": timings, "llm_usage": USAGE,
        "models": {k: os.environ.get(k) for k in ("REASONING_MODEL", "NON_REASONING_MODEL", "EMBED_MODEL",
                                                  "RERANK_MODEL")},
        "ao_commit": os.environ.get("AO_COMMIT"),
    }
    (out / "build.json").write_text(json.dumps(meta, indent=1))
    print("BUILD_DONE", json.dumps({"files": names, "tables": tables, "error": error}))


if __name__ == "__main__":
    main()
