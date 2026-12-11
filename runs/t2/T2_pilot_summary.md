# T2 Downstream Evaluation Summary

| method | model | ontology | n_q | answered | pass | acc | score | bi-bench | fdabench | kramabench | wall_s | in_K | uncached_K | out_K | calls |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude | claude | gold | 40 | 32 | 28 | 0.700 | 0.700 | 12/16 (0.75) | 7/13 (0.54) | 9/11 (0.82) | 399 | 2758.4 | 0.2 | 30.1 | 93 |
| claude | claude | none | 40 | 32 | 30 | 0.750 | 0.750 | 13/16 (0.81) | 12/13 (0.92) | 5/11 (0.45) | 426 | 1885.7 | 0.2 | 30.8 | 87 |
| claude | claude | pred:auto_ontology-gpt | 40 | 32 | 25 | 0.625 | 0.625 | 12/16 (0.75) | 7/13 (0.54) | 6/11 (0.55) | 461 | 2844.8 | 0.2 | 36.9 | 100 |
| claude | claude | pred:auto_ontology-hostedsonnet | 40 | 40 | 33 | 0.825 | 0.825 | 15/16 (0.94) | 11/13 (0.85) | 7/11 (0.64) | 486 | 2990.9 | 0.2 | 41.2 | 103 |
