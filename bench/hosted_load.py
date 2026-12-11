"""Load the pilot units into their own databases on the Railway Postgres so the hosted Auto Ontology app can build
ontologies for them. One database per unit: obench_<unit>. Tables are exactly the official naive DuckDB import
(lake_to_duckdb.py naming and types): no keys, no comments, no views.

    python hosted_load.py load      copy tables into the (already created) obench_* databases, grant SELECT
Create / drop the databases and the role with bench/hosted_db.sh.

Run inside the obench:poc container. Env: PG_ADMIN_URL (superuser URL, any database), OBENCH_READER_PW.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import duckdb

ROOT = Path("/poc")
PILOT = json.loads((ROOT / "bench" / "pilot.json").read_text())
ADMIN = os.environ["PG_ADMIN_URL"]
BASE = ADMIN.rsplit("/", 1)[0]
ROLE = "ao_obench_reader"


def db_name(unit: str) -> str:
    return "obench_" + unit.lower()


def admin_sql(con, sql: str) -> None:
    con.execute("CALL postgres_execute('adm', ?)", [sql])


def main() -> None:
    cmd = sys.argv[1]
    con = duckdb.connect()
    con.execute("INSTALL postgres; LOAD postgres;")
    con.execute(f"ATTACH '{ADMIN}' AS adm (TYPE postgres)")
    exists = con.execute(f"SELECT 1 FROM postgres_query('adm', 'SELECT 1 FROM pg_roles WHERE rolname=''{ROLE}''')").fetchall()
    if not exists:
        pw = os.environ["OBENCH_READER_PW"]
        admin_sql(con, f"CREATE ROLE {ROLE} LOGIN PASSWORD '{pw}'")
        admin_sql(con, f"ALTER ROLE {ROLE} SET default_transaction_read_only = on")
    report = {}
    for dataset, unit in PILOT["units"]:
        db = db_name(unit)
        src = ROOT / "runs" / "hosted" / f"{dataset}-{unit}" / "input"
        tables = json.loads((src / "tables.json").read_text())["tables"]
        # databases are created beforehand with psql (bench/hosted_db.sh create): no DDL on databases here
        con.execute(f"ATTACH '{src / (unit.replace('-', '_') + '.duckdb')}' AS src (READ_ONLY)")
        con.execute(f"ATTACH '{BASE}/{db}' AS dst (TYPE postgres)")
        counts = {}
        for table in tables.values():
            con.execute(f'CREATE TABLE dst.public."{table}" AS SELECT * FROM src.main."{table}"')
            n_src = con.execute(f'SELECT count(*) FROM src.main."{table}"').fetchone()[0]
            n_dst = con.execute(f'SELECT count(*) FROM dst.public."{table}"').fetchone()[0]
            counts[table] = [n_src, n_dst]
        con.execute(f"CALL postgres_execute('dst', 'GRANT USAGE ON SCHEMA public TO {ROLE}')")
        con.execute(f"CALL postgres_execute('dst', 'GRANT SELECT ON ALL TABLES IN SCHEMA public TO {ROLE}')")
        con.execute("DETACH dst")
        con.execute("DETACH src")
        admin_sql(con, f"GRANT CONNECT ON DATABASE {db} TO {ROLE}")
        bad = {t: c for t, c in counts.items() if c[0] != c[1]}
        report[db] = {"tables": len(counts), "rows": sum(c[1] for c in counts.values()), "mismatch": bad}
        print(db, report[db], flush=True)
    (ROOT / "runs" / "hosted" / "load_report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
