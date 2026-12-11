"""Wrapper around NVIDIA Auto Ontology (vendor/auto-ontology, pinned commit) for testing it on our data.

    python ao.py state                       start the Auto Ontology state Postgres (pgvector, Docker)
    python ao.py build --profile claude-sonnet --source erpnext [--allow REGEX] [--run NAME]
    python ao.py build --profile gpt --source duckdb:<file.duckdb> --run NAME
    python ao.py ui --run NAME [--profile P]  open the full Auto Ontology app (chat, terms, graph) on a built run
    python ao.py down                        stop everything

Each build gets its own state database (ao_<run>) so runs never mix. Output: runs/ao/<run>/
(ossie/ semantic_model.yaml, ontology.yaml, mapping.yaml; auto-ontology-model.yaml; build.json with timings
and token usage; auto-ontology.log). The ERPNext source is read with the SELECT-only login ao_erp_reader.

Secrets: .env (database URLs) and secrets.env (model keys), both gitignored.
"""
from __future__ import annotations

import argparse
import os
import re
import string
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor" / "auto-ontology"
PROJECT = "aopoc"
NETWORK = f"{PROJECT}_default"
STATE_PORT = "55433"
STATE_PW = "aopoc-local"  # local container only, published on 127.0.0.1


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def secrets() -> dict[str, str]:
    env = load_env(ROOT / ".env")
    env.update(load_env(ROOT / "secrets.env"))
    return env


def profile_env(name: str, sec: dict[str, str]) -> dict[str, str]:
    path = ROOT / "wrapper" / "profiles" / f"{name}.env"
    if not path.exists():
        sys.exit(f"no profile {name}: see wrapper/profiles/")
    out = {k: string.Template(v).substitute(sec) for k, v in load_env(path).items()}
    missing = [k for k, v in out.items() if k.endswith("API_KEY") and not v]
    if "EMBED_ENDPOINT" in out:  # profile brings its own embed/rerank (stub)
        if missing:
            sys.exit(f"missing keys in secrets.env for profile {name}: {missing}")
        return out
    if missing or not sec.get("NVIDIA_API_KEY"):
        sys.exit(f"missing keys in secrets.env for profile {name}: {missing or ['NVIDIA_API_KEY']}")
    nv = sec["NVIDIA_API_KEY"]
    out.update({
        "DEFAULT_MODELS_API_KEY": nv,
        "EMBED_ENDPOINT": "https://integrate.api.nvidia.com/v1", "EMBED_MODEL": "nvidia/nemotron-3.5-embed-1b",
        "EMBED_API_KEY": nv,
        "RERANK_ENDPOINT": "https://ai.api.nvidia.com/v1/retrieval/nvidia/nemotron-3.5-rerank-8b/reranking",
        "RERANK_MODEL": "nvidia/nemotron-3.5-rerank-8b", "RERANK_API_KEY": nv,
    })
    return out


def ao_commit() -> str:
    return subprocess.run(["git", "-C", str(VENDOR), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def image() -> str:
    return f"auto-ontology:poc-{ao_commit()[:8]}"


def compose_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env.update({"POSTGRES_USER": "postgres", "POSTGRES_PASSWORD": STATE_PW, "POSTGRES_PORT": f"127.0.0.1:{STATE_PORT}",
                "POSTGRES_DATABASE": "auto_ontology"})
    env.update(extra or {})
    return env


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    print("+", " ".join(c if "KEY" not in c and "://" not in c else c.split("=")[0] + "=***" for c in cmd))
    return subprocess.run(cmd, **kw)


def psql_state(sql: str) -> None:
    run(["docker", "exec", "postgres", "psql", "-U", "postgres", "-v", "ON_ERROR_STOP=1", "-c", sql], check=True)


def cmd_state(_args) -> None:
    run(["docker", "compose", "-p", PROJECT, "up", "-d", "--wait", "postgres"], cwd=VENDOR, env=compose_env(), check=True)


def source_url(src: str, sec: dict[str, str]) -> tuple[str, list[str]]:
    """Connection string as seen from inside the container, plus extra docker mounts."""
    if src == "erpnext":
        return sec["ERP_READER_URL"], []
    if src.startswith("duckdb:"):
        f = Path(src.removeprefix("duckdb:")).resolve()
        return f"duckdb:///src/{f.name}", ["-v", f"{f.parent}:/src:ro"]
    if src.startswith("postgresql://"):
        return src, []
    sys.exit("source: erpnext | duckdb:<file> | postgresql://...")


def cmd_build(args) -> None:
    sec = secrets()
    prof = profile_env(args.profile, sec)
    run_name = args.run or f"{args.source.split(':')[0]}-{args.profile}"
    if not re.fullmatch(r"[a-z0-9_-]+", run_name):
        sys.exit("run name: lowercase letters, digits, - and _")
    db = "ao_" + run_name.replace("-", "_")
    out = Path(args.out).resolve() if args.out else ROOT / "runs" / "ao" / run_name
    out.mkdir(parents=True, exist_ok=True)
    cmd_state(args)
    psql_state(f"DROP DATABASE IF EXISTS {db} WITH (FORCE)")
    psql_state(f"CREATE DATABASE {db}")
    run(["docker", "exec", "postgres", "psql", "-U", "postgres", "-d", db, "-c", "CREATE EXTENSION IF NOT EXISTS vector"],
        check=True)
    url, mounts = source_url(args.source, sec)
    base = ["docker", "run", "--rm", "--network", NETWORK,
            "-e", "POSTGRES_HOST=postgres", "-e", "POSTGRES_PORT=5432", "-e", "POSTGRES_USER=postgres",
            "-e", f"POSTGRES_PASSWORD={STATE_PW}", "-e", f"POSTGRES_DATABASE={db}"]
    run(base + [image(), "migrate"], check=True)
    envs = []
    for k, v in {**prof, "AO_COMMIT": ao_commit(), "CONNECTION_STRINGS": url}.items():
        envs += ["-e", f"{k}={v}"]
    build = ["--source", url, "--out", "/out"]
    if args.allow:
        build += ["--allow", args.allow]
    if args.deny:
        build += ["--deny", args.deny]
    done = run(base + envs + mounts + ["-v", f"{ROOT / 'wrapper'}:/wrapper:ro", "-v", f"{out}:/out",
                                       "-w", "/app", "-e", "PYTHONPATH=/app", "--entrypoint", "python", image(),
                                       "/wrapper/ao_build.py"] + build)
    print(f"\nrun {run_name}: exit {done.returncode}, output in {out}")
    sys.exit(done.returncode)


def cmd_ui(args) -> None:
    """Full Auto Ontology stack (web app on http://localhost:3000) over a built run's state database."""
    sec = secrets()
    db = "ao_" + args.run.replace("-", "_")
    prof = profile_env(args.profile, sec)
    env_file = {**load_env(VENDOR / ".env.example"), **prof,
                "POSTGRES_HOST": "postgres", "POSTGRES_USER": "postgres", "POSTGRES_PASSWORD": STATE_PW,
                "POSTGRES_DATABASE": db, "CONNECTION_STRINGS": sec["ERP_READER_URL"],
                "AUTH_SECRET": sec.get("AO_AUTH_SECRET") or os.urandom(24).hex(),
                "AUTO_ONTOLOGY_ADMIN_PASSWORD": sec.get("AO_ADMIN_PASSWORD") or "change-me-" + os.urandom(4).hex(),
                "PGADMIN_PASSWORD": os.urandom(12).hex(), "APP_URL": "http://localhost:3000"}
    (VENDOR / ".env").write_text("\n".join(f"{k}={v}" for k, v in env_file.items()) + "\n", encoding="utf-8")
    run(["docker", "compose", "-p", PROJECT, "up", "-d", "--build"], cwd=VENDOR,
        env=compose_env({"POSTGRES_DATABASE": db}), check=True)
    print(f"Auto Ontology UI: http://localhost:3000  (admin: {env_file['AUTO_ONTOLOGY_ADMIN_EMAIL']}, "
          "password: AO_ADMIN_PASSWORD in secrets.env, or the one written to vendor/auto-ontology/.env)")


def cmd_stub(_args) -> None:
    """OntologyBench's offline stub model on the wrapper network (for the stub profile)."""
    cmd_state(_args)
    run(["docker", "rm", "-f", "aopoc-stub"], capture_output=True)
    run(["docker", "run", "-d", "--name", "aopoc-stub", "--network", NETWORK,
         "-v", f"{ROOT / 'vendor' / 'OntologyBench' / 'harness'}:/h:ro", "-w", "/h", "obench:poc",
         "python", "-c", "from eob_t1 import stub_llm as s; from http.server import ThreadingHTTPServer as T; "
         "T(('0.0.0.0', 18080), s.Handler).serve_forever()"], check=True)


def cmd_down(_args) -> None:
    run(["docker", "rm", "-f", "aopoc-stub"], capture_output=True)
    run(["docker", "compose", "-p", PROJECT, "down"], cwd=VENDOR, env=compose_env())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("state").set_defaults(fn=cmd_state)
    b = sub.add_parser("build")
    b.add_argument("--profile", required=True)
    b.add_argument("--source", required=True)
    b.add_argument("--allow")
    b.add_argument("--deny")
    b.add_argument("--run")
    b.add_argument("--out", help="output dir (default runs/ao/<run>)")
    b.set_defaults(fn=cmd_build)
    u = sub.add_parser("ui")
    u.add_argument("--run", required=True)
    u.add_argument("--profile", default="claude-sonnet")
    u.set_defaults(fn=cmd_ui)
    sub.add_parser("stub").set_defaults(fn=cmd_stub)
    sub.add_parser("down").set_defaults(fn=cmd_down)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
