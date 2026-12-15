# T1 Objective Evaluation (11-Metric Protocol: S 5 / M 3 / O 3)

S layer (5): `parse`, `grain_lenient`, `join_semantic_f1`, `attr_semantics`, `metrics`; M layer (3): `column_binding`, `concept_match`, `conditional_mapping`; O layer (3): `relations`, `hierarchy`, `constraints`. Layer score = mean of applicable metrics in [0, 1]; Objective = (S + M + O) / 3, averaged within each dataset and then equally across datasets.

## 1. Main Table (S / M / O and Three Views)

| Config | Rank | Objective | S | M | O | Strict | Ok-Only |
|---|---:|---:|---:|---:|---:|---:|---:|
| gold-gold | 1 | 0.954 | 0.863 | 1.000 | 1.000 | 0.954 | 0.954 |
| t3v2-claude-claude-refines-auto_ontology-hostedsonnet | 2 | 0.407 | 0.557 | 0.436 | 0.228 | 0.407 | 0.407 |
| auto_ontology-gpt | 3 | 0.288 | 0.249 | 0.537 | 0.078 | 0.288 | 0.288 |
| t3v2-claude-claude-refines-auto_ontology-gpt | 4 | 0.253 | 0.448 | 0.231 | 0.080 | 0.253 | 0.253 |
| auto_ontology-hostedsonnet | 5 | 0.212 | 0.071 | 0.567 | 0.000 | 0.212 | 0.212 |

## 2. By Dataset (Objective, Main View)

| Config | bi-bench | fdabench | relbench | kramabench |
|---|---:|---:|---:|---:|
| gold-gold | 0.929 | 1.000 |  | 0.933 |
| t3v2-claude-claude-refines-auto_ontology-hostedsonnet | 0.546 | 0.571 |  | 0.104 |
| auto_ontology-gpt | 0.341 | 0.382 |  | 0.140 |
| t3v2-claude-claude-refines-auto_ontology-gpt | 0.173 | 0.332 |  | 0.253 |
| auto_ontology-hostedsonnet | 0.256 | 0.242 |  | 0.140 |

## 3. 11 Core Metrics Breakdown (Main View, non-ok = 0, Equal Dataset Weight)

| Config | parse | grain_lenient | join_semantic_f1 | attr_semantics | metrics | column_binding | concept_match | conditional_mapping | relations | hierarchy | constraints |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gold-gold | 0.000 | 1.000 | 0.997 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| t3v2-claude-claude-refines-auto_ontology-hostedsonnet | 0.485 | 0.788 | 0.699 | 0.398 | 0.227 | 0.524 | 0.484 | 0.000 | 0.263 | 0.267 | 0.154 |
| auto_ontology-gpt | 0.483 | 0.287 | 0.395 | 0.000 | 0.000 | 0.716 | 0.611 | 0.000 | 0.233 | 0.000 | 0.000 |
| t3v2-claude-claude-refines-auto_ontology-gpt | 0.646 | 0.621 | 0.557 | 0.200 | 0.048 | 0.294 | 0.277 | 0.000 | 0.077 | 0.000 | 0.162 |
| auto_ontology-hostedsonnet | 0.517 | 0.000 | 0.000 | 0.000 | 0.000 | 0.757 | 0.635 | 0.000 | 0.000 | 0.000 | 0.000 |

## 4. 11 Core Metrics Breakdown (Ok-Only, with Diagnostic pk / join_f1 / column_mapping)

| Config | parse | grain_lenient | join_semantic_f1 | attr_semantics | metrics | column_binding | concept_match | conditional_mapping | relations | hierarchy | constraints | pk | join_f1 | column_mapping |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gold-gold | 0.000 | 1.000 | 0.997 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.997 | 1.000 |
| t3v2-claude-claude-refines-auto_ontology-hostedsonnet | 0.485 | 0.788 | 0.699 | 0.398 | 0.227 | 0.524 | 0.484 | 0.000 | 0.263 | 0.267 | 0.154 | 0.704 | 0.710 | 0.667 |
| auto_ontology-gpt | 0.483 | 0.287 | 0.395 | 0.000 | 0.000 | 0.716 | 0.611 | 0.000 | 0.233 | 0.000 | 0.000 | 0.287 | 0.397 | 0.799 |
| t3v2-claude-claude-refines-auto_ontology-gpt | 0.646 | 0.621 | 0.557 | 0.200 | 0.048 | 0.294 | 0.277 | 0.000 | 0.077 | 0.000 | 0.162 | 0.547 | 0.559 | 0.358 |
| auto_ontology-hostedsonnet | 0.517 | 0.000 | 0.000 | 0.000 | 0.000 | 0.757 | 0.635 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.860 |
