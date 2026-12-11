#!/usr/bin/env bash
# Databases for the hosted-app pilot on the Railway Postgres (run from the POC folder, Git Bash).
#   bash bench/hosted_db.sh create   create empty obench_* databases (drops old copies first)
#   bash bench/hosted_db.sh drop     CLEANUP: drop all obench_* databases and the role ao_obench_reader
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a
PSQL="/c/Program Files/PostgreSQL/19/bin/psql.exe"
ADMIN="${AO_PG_URL%/*}/postgres"
UNITS=$(python -c "import json;print(' '.join(u.lower() for _,u in json.load(open('bench/pilot.json'))['units']))")
case "$1" in
  create)
    for u in $UNITS; do
      "$PSQL" "$ADMIN" -X -q -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS obench_$u WITH (FORCE)" -c "CREATE DATABASE obench_$u"
      echo "created obench_$u"
    done ;;
  drop)
    for u in $UNITS; do
      "$PSQL" "$ADMIN" -X -q -c "DROP DATABASE IF EXISTS obench_$u WITH (FORCE)" && echo "dropped obench_$u"
    done
    "$PSQL" "$ADMIN" -X -q -c "DROP ROLE IF EXISTS ao_obench_reader" && echo "dropped role ao_obench_reader" ;;
  *) echo "usage: $0 create|drop"; exit 2 ;;
esac
