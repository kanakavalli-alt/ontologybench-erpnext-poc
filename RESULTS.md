# OntologyBench pilot: NVIDIA Auto Ontology, results guide

Research pilot, 11 Dec 2026. All scoring uses the official OntologyBench code (HKUST-KnowComp/OntologyBench, commit
6988e1e0) and the official data package (Hugging Face `Eason-nuo/OntologyBench`). Pilot scope: **8 units, 40
questions**, the same units for every stage.

| Unit | Dataset | Questions |
|---|---|---:|
| 149612320, 151159190, 162319649, 165790004, 280113507 | BI-Bench (Power BI projects) | 16 |
| genes, regional_sales | FDABench (BIRD databases) | 13 |
| archeology | KramaBench (multi-format data lake) | 11 |

Abbreviations: **AO** = NVIDIA Auto Ontology. **S / M / O** = semantic, mapping and ontology layers of the 11-metric
T1 score (0 to 1, higher is better).

---

## The ontologies compared

| Name in this guide | What it is | Built by |
|---|---|---|
| Gold | The benchmark's hand-verified reference ontology | OntologyBench authors |
| Official AO + GPT | AO ontologies from the official data package (also DeepSeek and GLM versions) | OntologyBench authors |
| Hosted AO + Sonnet | Built by the hosted Auto Ontology app with Claude Sonnet via OpenRouter | This pilot |
| Repaired (T3) | The two AO ontologies above after Claude Code + Sonnet repaired them from T2 feedback | This pilot |
| None | No ontology, only the raw data | — |

---

## T1: ontology quality against gold

Source: [runs/t1-t3cmp/T3_T1_before_after.md](runs/t1-t3cmp/T3_T1_before_after.md) (originals, repaired and gold scored
together) and [runs/t1-official/T1_pilot_8units.md](runs/t1-official/T1_pilot_8units.md) (DeepSeek and GLM included).

| Ontology | Objective | S | M | O |
|---|---:|---:|---:|---:|
| Gold scored against itself (checks the scorer) | 0.954 | 0.863 | 1.000 | 1.000 |
| **Hosted AO + Sonnet, repaired (T3)** | **0.407** | 0.557 | 0.436 | 0.228 |
| Official AO + GPT | 0.288 | 0.249 | 0.537 | 0.078 |
| Official AO + DeepSeek | 0.281 | 0.236 | 0.536 | 0.072 |
| Official AO + GLM | 0.280 | 0.232 | 0.537 | 0.070 |
| Official AO + GPT, repaired (T3) | 0.253 | 0.448 | 0.231 | 0.080 |
| Hosted AO + Sonnet | 0.212 | 0.071 | 0.567 | 0.000 |

Key metrics:

| Ontology | Primary keys (`grain_lenient`) | Joins (`join_semantic_f1`) | Column meaning (`attr_semantics`) | Concept ↔ column (`column_binding`) | Relations |
|---|---:|---:|---:|---:|---:|
| Gold | 1.000 | 0.997 | 1.000 | 1.000 | 1.000 |
| Hosted AO + Sonnet | 0.000 | 0.000 | 0.000 | 0.757 | 0.000 |
| Hosted AO + Sonnet, repaired | 0.788 | 0.699 | 0.398 | 0.524 | 0.263 |
| Official AO + GPT | 0.287 | 0.395 | 0.000 | 0.716 | 0.233 |
| Official AO + GPT, repaired | 0.621 | 0.557 | 0.200 | 0.294 | 0.077 |

**Reading it**
- **Every AO ontology is far from gold:** about 0.21–0.29, against 0.954.
- **The hosted app found no primary keys or joins** in any database. Its compile wrote only placeholder terms.
- **Repair helps keys and joins.** The repaired hosted ontology has the best non-gold score. The official T3 scorer, on
  the units Claude changed, gives hosted 0.238 → 0.497 and GPT 0.301 → 0.307
  ([runs/t3-v2-scores](runs/t3-v2-scores)).
- **The repaired copies' M-layer drop is probably a scoring artefact.** The originals get M-layer credit from AO's
  native model file; the repaired copies don't carry that file. The official T3 scorer, which handles both the same
  way, shows almost no change for GPT.

---

## T2: does an ontology help a data agent answer questions?

Agent: Claude Code + Sonnet 5.5, high effort, official sandbox. Source:
[runs/t2/T2_pilot_summary.md](runs/t2/T2_pilot_summary.md). The p-value is a paired permutation test against "None".

| Ontology given to the agent | Overall | BI-Bench | FDABench | KramaBench | vs. None | p-value |
|---|---:|---:|---:|---:|---:|---:|
| None | 75.0% | 81.2 | 92.3 | 45.5 | — | — |
| Gold | 70.0% | 75.0 | 53.8 | 81.8 | −5.0 | 0.79 |
| Official AO + GPT | 62.5% | 75.0 | 53.8 | 54.5 | −12.5 | 0.22 |
| Hosted AO + Sonnet | 82.5% | 93.8 | 84.6 | 63.6 | +7.5 | 0.37 |

**Reading it**
- **Nothing is statistically significant.** With 40 questions, a gap of a few questions is noise.
- **About a quarter of sessions failed for a reason unrelated to the ontology.** The agent wrote helper scripts to
  `/tmp`, the sandbox refused, and Claude Code then blocked every later command. The official harness keeps these
  invalid runs and never retries them. That explains, for example, gold's low FDABench score: gold lost a whole
  regional_sales batch this way.
- **The ontology matters most where the raw data is messy.** On KramaBench (multi-format files), gold gives 81.8% against
  45.5% with no ontology.

---

## T3: repair the ontology from feedback, then test again

Official T3 v2 protocol in "fixed-input" mode. Claude Code + Sonnet repairs each AO ontology using only the 21 feedback
questions (official zero-leakage bundle). The 19 held-out questions are never shown to it.

**Repaired T1:** see the T1 tables above (rows marked "repaired").

**Repaired T2** on the same questions. Source: [runs/T3_heldout_comparison.md](runs/T3_heldout_comparison.md).

| Ontology given to the agent | Feedback questions (21) | Held-out questions (19) | All 40 |
|---|---:|---:|---:|
| None | 76.2 | 73.7 | 75.0 |
| Gold | 71.4 | 68.4 | 70.0 |
| Official AO + GPT, original | 66.7 | 57.9 | 62.5 |
| Official AO + GPT, repaired | 71.4 | 63.2 | 67.5 |
| Hosted AO + Sonnet, original | 85.7 | 78.9 | 82.5 |
| Hosted AO + Sonnet, repaired | 71.4 | 52.6 | 62.5 |

**Reading it**
- **GPT ontology:** repair improved both T1 and T2, by +1 question on held-out and +2 overall.
- **Hosted ontology:** repair greatly improved T1 but lowered T2. The repaired-ontology runs had more invalid sessions
  (5–6 of 12, against 2–3 of 12 in the first T2 run), which drives most of that drop.
- **Conclusion for the pilot:** T1 shows clear, measurable differences. T2 and T3 at 40 questions are dominated by
  agent-session noise. They need the full 311 questions, or retries of invalid sessions, before drawing conclusions.

Sessions per condition (12 each):

| Condition | ok | invalid | no output |
|---|---:|---:|---:|
| None | 9 | 2 | 1 |
| Gold | 10 | 2 | 0 |
| Official AO + GPT | 9 | 3 | 0 |
| Hosted AO + Sonnet | 9 | 3 | 0 |
| Official AO + GPT, repaired | 6 | 6 | 0 |
| Hosted AO + Sonnet, repaired | 7 | 5 | 0 |

---

## Where everything is

**Setup (how the validation runs)**

| File | What it does |
|---|---|
| [README.md](README.md) | Wrapper, versions, smoke test, deviations |
| [ao.py](ao.py), [wrapper/ao_build.py](wrapper/ao_build.py), [wrapper/profiles/](wrapper/profiles) | Our Auto Ontology wrapper (local builds, model profiles) |
| [bench/Dockerfile](bench/Dockerfile) | The `obench:poc` image all scoring and agents run in |
| [bench/pilot.json](bench/pilot.json) | The 8 pilot units and conditions |
| [bench/convert_unit.py](bench/convert_unit.py) | Official Ossie → EOB conversion and format validation |
| [bench/hosted_load.py](bench/hosted_load.py), [bench/hosted_db.sh](bench/hosted_db.sh), [bench/hosted_convert.py](bench/hosted_convert.py) | Loading pilot data into Postgres for the hosted app; turning its exports into T1 runs |
| [bench/run_pilot.sh](bench/run_pilot.sh) | T1 scoring, T2 run and T2 evaluation commands |
| [bench/t3_plan.json](bench/t3_plan.json) | T3 repair configurations |
| [vendor/OntologyBench/harness/RUNBOOK.md](vendor/OntologyBench/harness/RUNBOOK.md) | Official runbook these steps follow |

**Results**

| Stage | Results | Raw outputs |
|---|---|---|
| T1 | [runs/t1-official/T1_pilot_8units.md](runs/t1-official/T1_pilot_8units.md) | `runs/t1-official/runs/<config>/<unit>/eob/` (ontology YAML), `scores-11metrics/` |
| T2 | [runs/t2/T2_pilot_summary.md](runs/t2/T2_pilot_summary.md) | `runs/t2/<config>/<unit>/` (answers, transcript, audit), `runs/t2/eval.jsonl` |
| T3 repair | [runs/t3.log](runs/t3.log) | `runs/t3-bundle/` (feedback), `runs/t3-v2/` (repair sessions), `runs/t1-t3v2-registry/` (repaired ontologies) |
| T3, repaired T1 | [runs/t1-t3cmp/T3_T1_before_after.md](runs/t1-t3cmp/T3_T1_before_after.md) | `runs/t3-v2-scores/` (official before/after) |
| T3, repaired T2 | [runs/T3_heldout_comparison.md](runs/T3_heldout_comparison.md) | `runs/t3-v2-downstream/`, `runs/t3-v2-downstream-scores/` |
| Gold ontologies | — | `data/OntologyBench-Data/gold-ontology/<dataset>/<unit>/` |

To show an ontology side by side, open the same unit in gold and in a prediction, for example
`data/OntologyBench-Data/gold-ontology/fdabench/genes/genes.semantic_model.yaml` and
`runs/t1-t3v2-registry/runs/t3v2-claude-claude-refines-auto_ontology-hostedsonnet/fdabench-genes/eob/genes.semantic_model.yaml`.

---

## Deviations from the official protocol

- **Pilot size:** 8 units / 40 questions, not 109 units / 311 questions.
- **Docker sandbox:** Docker instead of the official bubblewrap sandbox (Windows host).
- **No Auto Ontology + Sonnet from our own wrapper:** there was no Anthropic API credit or OpenRouter key. The hosted
  app stands in for that condition, and its compile produced no keys or joins.
- **GPT condition:** uses the official AO + GPT ontologies, not our own rebuild (the OpenAI account has no credit).
- **Agent:** Claude Code ran on Claude subscription tokens rather than an API key. The second half of the T3 downstream
  run used a second account after the first hit its 5-hour limit. Only sessions that produced no output were re-run.
- **Hosted ontology export:** AO's Ossie export leaves the concept mapping empty. As the official scorer does for AO, the
  native AO export was added so the M layer is scored.
