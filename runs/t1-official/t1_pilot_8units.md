# T1 Objective Evaluation (11-Metric Protocol: S 5 / M 3 / O 3)

S layer (5): `parse`, `grain_lenient`, `join_semantic_f1`, `attr_semantics`, `metrics`; M layer (3): `column_binding`, `concept_match`, `conditional_mapping`; O layer (3): `relations`, `hierarchy`, `constraints`. Layer score = mean of applicable metrics in [0, 1]; Objective = (S + M + O) / 3, averaged within each dataset and then equally across datasets.

## 1. Main Table (S / M / O and Three Views)

| Config | Rank | Objective | S | M | O | Strict | Ok-Only |
|---|---:|---:|---:|---:|---:|---:|---:|
| gold-gold | 1 | 0.954 | 0.863 | 1.000 | 1.000 | 0.954 | 0.954 |
| auto_ontology-gpt | 2 | 0.288 | 0.249 | 0.537 | 0.078 | 0.288 | 0.288 |
| auto_ontology-deepseek | 3 | 0.281 | 0.236 | 0.536 | 0.072 | 0.281 | 0.281 |
| auto_ontology-glm | 4 | 0.280 | 0.232 | 0.537 | 0.070 | 0.280 | 0.280 |
| auto_ontology-hostedsonnet | 5 | 0.212 | 0.071 | 0.567 | 0.000 | 0.212 | 0.212 |

## 2. By Dataset (Objective, Main View)

| Config | bi-bench | fdabench | relbench | kramabench |
|---|---:|---:|---:|---:|
| gold-gold | 0.929 | 1.000 |  | 0.933 |
| auto_ontology-gpt | 0.341 | 0.382 |  | 0.140 |
| auto_ontology-deepseek | 0.343 | 0.361 |  | 0.140 |
| auto_ontology-glm | 0.338 | 0.361 |  | 0.140 |
| auto_ontology-hostedsonnet | 0.256 | 0.242 |  | 0.140 |

## 3. 11 Core Metrics Breakdown (Main View, non-ok = 0, Equal Dataset Weight)

| Config | parse | grain_lenient | join_semantic_f1 | attr_semantics | metrics | column_binding | concept_match | conditional_mapping | relations | hierarchy | constraints |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gold-gold | 0.000 | 1.000 | 0.997 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| auto_ontology-gpt | 0.483 | 0.287 | 0.395 | 0.000 | 0.000 | 0.716 | 0.611 | 0.000 | 0.233 | 0.000 | 0.000 |
| auto_ontology-deepseek | 0.483 | 0.262 | 0.384 | 0.000 | 0.000 | 0.715 | 0.611 | 0.000 | 0.215 | 0.000 | 0.000 |
| auto_ontology-glm | 0.483 | 0.256 | 0.375 | 0.000 | 0.000 | 0.715 | 0.611 | 0.000 | 0.211 | 0.000 | 0.000 |
| auto_ontology-hostedsonnet | 0.517 | 0.000 | 0.000 | 0.000 | 0.000 | 0.757 | 0.635 | 0.000 | 0.000 | 0.000 | 0.000 |

## 4. 11 Core Metrics Breakdown (Ok-Only, with Diagnostic pk / join_f1 / column_mapping)

| Config | parse | grain_lenient | join_semantic_f1 | attr_semantics | metrics | column_binding | concept_match | conditional_mapping | relations | hierarchy | constraints | pk | join_f1 | column_mapping |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gold-gold | 0.000 | 1.000 | 0.997 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.997 | 1.000 |
| auto_ontology-gpt | 0.483 | 0.287 | 0.395 | 0.000 | 0.000 | 0.716 | 0.611 | 0.000 | 0.233 | 0.000 | 0.000 | 0.287 | 0.397 | 0.799 |
| auto_ontology-deepseek | 0.483 | 0.262 | 0.384 | 0.000 | 0.000 | 0.715 | 0.611 | 0.000 | 0.215 | 0.000 | 0.000 | 0.262 | 0.385 | 0.794 |
| auto_ontology-glm | 0.483 | 0.256 | 0.375 | 0.000 | 0.000 | 0.715 | 0.611 | 0.000 | 0.211 | 0.000 | 0.000 | 0.253 | 0.376 | 0.800 |
| auto_ontology-hostedsonnet | 0.517 | 0.000 | 0.000 | 0.000 | 0.000 | 0.757 | 0.635 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.860 |
