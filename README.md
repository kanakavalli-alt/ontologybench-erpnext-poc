# OntologyBench × NVIDIA Auto Ontology: research pilot

Does an ontology that an AI builds on its own help a data agent answer business questions better? This
repository tests that question for [NVIDIA Auto Ontology](https://github.com/NVIDIA/auto-ontology), using the
official [OntologyBench](https://github.com/HKUST-KnowComp/OntologyBench) benchmark from HKUST KnowComp
([arXiv:2612.10226](https://arxiv.org/abs/2612.10226)).

It has two parts:

1. **A wrapper (`ao.py`)** that runs Auto Ontology headless or with its web app. You choose the chat model
   (Claude Sonnet or GPT) and the data source (Postgres, DuckDB, or OntologyBench's masked data lakes).
2. **A pilot benchmark (`bench/`)** that runs all three OntologyBench stages on Auto Ontology ontologies with
   the official scoring code and data:

   | Stage | Question it answers |
   |---|---|
   | **T1 · Construct** | How close is the ontology Auto Ontology builds to the human-verified gold ontology? (11 metrics across the semantic, mapping and ontology layers) |
   | **T2 · Utilize** | Does giving that ontology to an agent improve its answers, compared with no ontology and with the gold one? |
   | **T3 · Refine** | When an agent repairs the ontology from its wrong answers, does that help on questions it hasn't seen? |

> **Status:** research pilot. 8 data units and 40 questions, out of the benchmark's 109 units and 311 questions.
> T1 differences are clear. At this size, T2 and T3 differences are not statistically significant. Read them
> as signals, not conclusions.

---

## Key findings (pilot)

Full tables, method notes and caveats: **[RESULTS.md](RESULTS.md)**.

**T1: Auto Ontology maps columns but misses business meaning.**
Both Auto Ontology builds score about 0.21–0.29 overall, against 0.95 for gold. Column-to-concept binding is
reasonable (0.72–0.76). Units and value meanings, metric formulas, hierarchies and business rules all score 0.
([runs/t1-official/t1_pilot_8units.md](runs/t1-official/t1_pilot_8units.md))

| Ontology | Overall | S · semantic | M · mapping | O · ontology |
|---|---:|---:|---:|---:|
| Gold (scorer check) | 0.954 | 0.863 | 1.000 | 1.000 |
| Auto Ontology + GPT (official package) | 0.288 | 0.249 | 0.537 | 0.078 |
| Auto Ontology + Claude Sonnet (hosted app) | 0.212 | 0.071 | 0.567 | 0.000 |

**T2: the best accuracy came from the agent, not the ontology.**
The Claude-built ontology scored highest (82.5%). That run also used the most input tokens, tool calls and time,
which points to the agent doing the work by exploring the schema and sampling the data itself. None of the
differences are significant (p ≥ 0.22), and about a quarter of sessions failed for sandbox reasons unrelated to
the ontology. ([runs/t2/t2_pilot_summary.md](runs/t2/t2_pilot_summary.md))

| Ontology given to the agent | Accuracy | Input tokens | Tool calls | Time |
|---|---:|---:|---:|---:|
| None | 75.0% | 1.89M | 87 | 426 s |
| Gold | 70.0% | 2.76M | 93 | 399 s |
| Auto Ontology + GPT | 62.5% | 2.84M | 100 | 461 s |
| Auto Ontology + Claude Sonnet | 82.5% | 2.99M | 103 | 486 s |

**T3: repair improved the structure, not the answers.**
After Claude Code repaired the ontologies from 21 feedback questions, the Claude-built ontology's T1 score nearly
doubled (0.21 → 0.41). Its accuracy fell from 85.7% to 71.4% on the questions it had seen, and from 78.9% to 52.6% on
the 19 held-out questions. The GPT ontology improved slightly but still trailed having no ontology at all.
([runs/t1-t3cmp/t3_t1_before_after.md](runs/t1-t3cmp/t3_t1_before_after.md),
[runs/t3_heldout_comparison.md](runs/t3_heldout_comparison.md))

---

## Repository layout

```
ao.py                     Auto Ontology wrapper (build / ui / state / stub / down)
wrapper/ao_build.py       headless build driver used by ao.py
bench/
  Dockerfile              obench:poc image: official OntologyBench harness + Claude Code CLI
  pilot.json              the 8 pilot units
  ao_t1.py                Auto Ontology T1 builds for the pilot units
  convert_unit.py         official Ossie → EOB conversion and format validation
  run_pilot.sh            T1 scoring, T2 run and T2 evaluation
  t3_plan.json            T3 repair configurations
  hosted_*.py/.sh         load pilot data for a hosted Auto Ontology app and convert its exports
runs/                     result summaries (raw run outputs are not committed)
RESULTS.md                full results guide
secrets.env.example       template for model keys
```

**Not in this repository** (gitignored, recreate as shown below):

- `vendor/`: the pinned Auto Ontology and OntologyBench clones
- `data/`: the OntologyBench data package (about 9 GB)
- `runs/` raw outputs: ontologies, agent transcripts, score files
- `.env`, `secrets.env`: credentials

---

## Setup

**Prerequisites:** Docker Desktop, Python 3.10+, Git, and the
[Hugging Face CLI](https://huggingface.co/docs/huggingface_hub/guides/cli). The harness is Linux-only, so on
Windows and macOS all scoring and agent runs happen inside the `obench:poc` container.

```bash
# 1. Pinned dependencies (LF line endings: CRLF breaks the Auto Ontology image's entrypoint)
git clone -c core.autocrlf=false https://github.com/NVIDIA/auto-ontology vendor/auto-ontology
git -C vendor/auto-ontology checkout ce28b0ee
git clone -c core.autocrlf=false https://github.com/HKUST-KnowComp/OntologyBench vendor/OntologyBench
git -C vendor/OntologyBench checkout 6988e1e0

# 2. Official data package
huggingface-cli download Eason-nuo/OntologyBench --repo-type dataset --local-dir data/OntologyBench-Data

# 3. Credentials
cp secrets.env.example secrets.env     # model keys; see the comments in the file
# .env: database URLs for any Postgres sources you want the wrapper to read

# 4. Benchmark image (build context is bench/)
docker build -t obench:poc bench

# 5. Masked data lake for the pilot units, written to data/eob-lake
#    Use OntologyBench's official lake_build (vendor/OntologyBench/lake_build). FDABench units also need the BIRD download.
```

Model keys (see `secrets.env.example`):

| Key | Used for |
|---|---|
| `CLAUDE_API_KEY` / `GPT_API_KEY` | Auto Ontology's chat model (any OpenAI-compatible endpoint) |
| `NVIDIA_API_KEY` | Embedding and rerank, the same for every build (free key from build.nvidia.com) |
| `CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY` | The answering and repair agent (Claude Code) in T2 and T3 |

### Smoke test (no keys, no cost)

```bash
python ao.py stub                                              # start OntologyBench's offline stub model
python ao.py build --profile stub --source <source> --run smoke
```

The `stub` profile points Auto Ontology at that offline model, so a build runs with no keys and no cost. The
output can go through the official converter, validators and 11-metric scorer to check the whole pipeline. The
scores are meaningless, because the stub returns empty content.

---

## Usage

### Build an ontology with Auto Ontology

```bash
python ao.py build --profile claude-sonnet --source <source> --allow "<table regex>" --run my-sonnet-build
python ao.py build --profile gpt --source duckdb:<file.duckdb> --run my-gpt-build
python ao.py ui --run my-sonnet-build      # Auto Ontology web app on http://localhost:3000
python ao.py down
```

Each run gets its own state database, so builds never mix. Output goes to `runs/ao/<run>/`:

- `ossie/{semantic_model,ontology,mapping}.yaml`: the Apache Ossie export
- `auto-ontology-model.yaml`: Auto Ontology's native model
- `build.json`: tables compiled, timings, LLM calls and tokens
- `auto-ontology.log`

### Run the pilot benchmark

```bash
python bench/ao_t1.py                                                     # T1 builds for the pilot units
docker run --rm -v "$PWD:/poc" --env-file secrets.env obench:poc bash bench/run_pilot.sh t1score
docker run --rm -v "$PWD:/poc" --env-file secrets.env obench:poc bash bench/run_pilot.sh t2
docker run --rm -v "$PWD:/poc" obench:poc bash bench/run_pilot.sh t2eval
```

On Windows `cmd`, use `"%cd%:/poc"` instead of `"$PWD:/poc"`. The `ONTOLOGIES`, `EOB_T1_DIR` and `JOBS`
environment variables choose the conditions, where predicted ontologies are read from, and how many runs go in
parallel. T3 follows the official runbook (`vendor/OntologyBench/harness/RUNBOOK.md`) with the configurations
in `bench/t3_plan.json`.

---

## Versions and deviations

**Pinned versions**

- **Auto Ontology `ce28b0ee`** (2 Dec 2026): the last commit that exports Apache Ossie `0.2.0.dev0`. Later
  commits export `0.3.0.dev0`, which OntologyBench's converter and validators can't read yet.
- **OntologyBench `6988e1e0`** (7 Dec 2026).

**Deviations from the official protocol** (details in [RESULTS.md](RESULTS.md#deviations-from-the-official-protocol))

- Pilot size: 8 units and 40 questions, instead of 109 units and 311 questions.
- Docker sandbox instead of the official bubblewrap sandbox with an allowlist proxy.
- Embedding and rerank use NVIDIA's hosted Nemotron endpoints, not self-hosted copies of the same models.
- The GPT condition uses the official package's Auto Ontology + GPT ontologies. The Claude condition was built by
  a hosted Auto Ontology deployment, not by this wrapper.
- The agent ran on Claude subscription tokens. Sessions that produced no output were re-run; invalid sessions
  were kept, as the official harness does.

## Next steps

- Run the full 311 questions, retrying sessions that fail for sandbox reasons.
- Build the Claude condition with this wrapper on the pinned commit, so the two builds differ only in the
  chat model.
- Apply the same method to our 972-table ERPNext dataset to compare Auto Ontology, Databricks Genie and Fabric
  Data Agent.

## Credits and licences

- **OntologyBench**: HKUST KnowComp. *OntologyBench: Benchmarking How Agents Construct, Utilize, and Refine
  Ontologies for Enterprise Data*, [arXiv:2612.10226](https://arxiv.org/abs/2612.10226). Code:
  [HKUST-KnowComp/OntologyBench](https://github.com/HKUST-KnowComp/OntologyBench). Data:
  [Eason-nuo/OntologyBench](https://huggingface.co/datasets/Eason-nuo/OntologyBench).
- **Auto Ontology**: NVIDIA, Apache 2.0. [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology).

Neither project is included or redistributed here. Each is cloned from its own source under its own licence.
This is independent research by INI8 Labs and is not affiliated with HKUST or NVIDIA.
