#!/usr/bin/env bash
# Pilot scoring + T2, run inside the obench:poc container (see README). All scoring code is official OntologyBench.
#   bash bench/run_pilot.sh t1score   11-metric T1 scores of our Auto Ontology builds against the gold ontologies
#   bash bench/run_pilot.sh t2        answer the 40 pilot questions under the 4 conditions (Claude Code + Sonnet)
#   bash bench/run_pilot.sh t2eval    official T2 evaluation + paired permutation tests vs "none"
set -euo pipefail
cd /poc
H=vendor/OntologyBench/harness
UNITS=$(python -c "import json;print(' '.join(u for _,u in json.load(open('bench/pilot.json'))['units']))")
export EOB_CLI_MODEL_CLAUDE_CLAUDE="${EOB_CLI_MODEL_CLAUDE_CLAUDE:-claude-sonnet-5-5}"

case "${1:-}" in
  t1score)
    python $H/scripts/score_t1.py --t1-dir runs/t1 --gold-dir "$EOB_GOLD_DIR" --lake-dir "$EOB_LAKE_DIR" \
      --meta-dir "$EOB_EVAL_META_DIR" --jobs 4
    python $H/scripts/score_report_11metrics.py --in-dir runs/t1/scores-11metrics
    ;;
  t2)
    # Claude Code signs in with a subscription token (claude setup-token) or an API key with credit. The token wins:
    # an API key in the environment would take priority inside Claude Code, so it is dropped when a token is set.
    if [ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]; then unset ANTHROPIC_API_KEY; else
      : "${ANTHROPIC_API_KEY:?set CLAUDE_CODE_OAUTH_TOKEN (subscription) or ANTHROPIC_API_KEY}"; fi
    # ONTOLOGIES / EOB_T1_DIR pick the conditions and where pred:<config> ontologies live (default: our T1 runs).
    python $H/scripts/run_t2.py --methods claude --model claude --effort high \
      --ontologies ${ONTOLOGIES:-none pred:auto_ontology-sonnet pred:auto_ontology-gpt gold} \
      --units $UNITS --out-dir "${T2_OUT:-runs/t2}" --jobs "${JOBS:-4}"
    ;;
  t2eval)
    python -m eob_t2.evaluate --runs-dir runs/t2 --questions "$EOB_T2_DATA_DIR/questions.jsonl"
    python $H/scripts/score_t2_official.py --eval-jsonl runs/t2/eval.jsonl --baseline none
    ;;
  *) echo "usage: $0 t1score|t2|t2eval"; exit 2 ;;
esac
