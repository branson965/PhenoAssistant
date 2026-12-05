# External coverage closure and BLADE specification feasibility
2026-12-04. Internal AI-assisted research record; not manuscript prose or author-approved protocol.

## Sprint 76 closure
User-reported Plato execution passed runner blob, original receipt digest, selftest and output digest. Receipt SHA256 aa0aab1007e4ddd169a48d7fe3372c48244360fab1b31dde7e62b956869f9070. Prior v0.1 receipt 36db64e402aa1776d1730907c28fc2313fd2e61c3d9a67ffde38fa26a8f39ab9 preserved. 4194 released rows, 810 neutral, 208 compliant. Model totals Sonnet 101/126, Haiku 58/122, Qwen3 235B 6/258, Qwen3 Coder 43/304. Verdict totals compliant 208, minor 433, major 156, noncompliant 13. Six of 12 cells meet frozen minimum 10; only Sonnet covers all 3. No ranking analysis. No retrospective relaxation; close this diagnostic. Differential retention descriptive, no causal judge bias or novelty claim.

## Sprint 77: public annotation structural inventory
BLADE pinned tree 6118fa8d5007b91aa8c91c518182db82446a4547. Parsed the 12 publicly released annotations.csv blobs as CSV and model_spec_json/transform_spec_json as JSON in connector-side JS; counted fields, no code executed, no source data files opened, no statistical outcomes extracted or displayed. These are raw rows, not unique accepted analyses or independent studies. All 206 model entries have nonempty code; 194 have nonempty rationale; zero explicit is_negative=true and zero populated model dependencies arrays. Absence of this field does not exclude linkage via other fields/graphs. No JSON parse errors in these two spec columns. Not a reproduction of paper counts. Source-level rights unresolved. BLADE paper explicitly already supports multiple defensible decision paths (https://aclanthology.org/2024.findings-emnlp.815/); no novelty claim for multi-reference evaluation.

Dataset | model rows | code+rationale | transform rows
---|---:|---:|---:
affairs | 11 | 5 | 10
amtl | 4 | 3 | 14
boxes | 5 | 5 | 8
caschools | 6 | 6 | 6
crofoot | 11 | 9 | 15
fish | 10 | 10 | 13
hurricane | 18 | 18 | 7
mortgage | 6 | 6 | 24
panda_nuts | 73 | 73 | 12
reading | 12 | 9 | 24
soccer | 41 | 41 | 40
teachingratings | 9 | 9 | 15

## Proposed next gate, not a frozen confirmatory protocol
Do not execute BLADE load_ground_truth (it can execute stored transform code and load pickle). Before source data access: confirm source-level terms and author scope; identify independent source analyses with complete ordered transforms, model code, coefficient/test target, common estimand/null/sidedness/alpha, unit/dependence, weights/missingness, and review eligibility without significance-driven selection. If model specs cannot be reconstructed, record not reproducible rather than fill missing analysis choices as original expert methods. A separately designed prospective pilot may be labelled as such, not original canonical reproduction. For first feasibility review, use alphabetical dataset order, inspect all model entries within each dataset, stop only on documented rights or reconstruction feasibility, not observed conclusions. Source shared with earlier Agentic Forking Path soccer study cannot count as independent confirmation. No new model calls or GPU. Independent statistician review and isolated implementation required before statistical admissibility claims. 15 Dec canonical reproduction checkpoint remains. Fisher-R1 external dependency unresolved. Score 3/12 = 25%, main-track NO-GO, 60% aspiration only.
