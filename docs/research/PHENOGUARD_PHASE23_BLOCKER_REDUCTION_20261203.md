# Phase 2/3 blocker reduction
2026-12-03. Internal AI-assisted research notes, not submission text.

## Verified this sprint
- Independent JavaScript exhaustive mask enumeration reproduced all four public integer witnesses from 227e800501a632f2dc574df496b7ff4d753faae2: complete/block tails 2208/6, 2286/32, 302/2, 342/16; denominators 12870 and 256 respectively. This is independent arithmetic implementation, not independent human review.
- Python reference runner 3545af4e19adb231a2b6e81b054aa7b9ef432f4a implements exact fixed-quota stratified enumeration and integer subset-sum counting, tests all 4 witnesses, 64 additional synthetic arithmetic comparisons, 24 invariance checks, 4 invalid inputs and 3 boundary checks. Runtime pending on Plato. Conventional algorithms, no novelty claim. Explicit caps, integer outcomes, no implicit rounding, two arms, no automatic assignment-unit mapping.
- Metadata preflight d6af46aff6f15f4582938c7a2f479bafeb280d6f binds reference receipt and reports HOLD. Not a release mechanism or a substitute for independent source approval.

## Competitor boundaries, verified public papers
Fisher-R1 v1 https://arxiv.org/html/2608.07437v1 sections 3.1/3.2 and B.1: P-Bench tasks require selected method, executed p-value and binary conclusion; curation discards ambiguous/inconsistent reference cases. 425 tasks across 17 families. This supports a distinction in evaluation target, not a proof that every actual task has fully specified design or that our proposed benchmark is novel. Latest v2 HTML unavailable; Hugging Face dataset page and API inaccessible via browser. Dataset licence not established, article CC BY 4.0 does not relicense its data. Task inventory not reviewed. Do not download or redistribute until rights verified.
StatABench https://arxiv.org/html/2606.22977v1 sections 3 and appendices E/H: 404 closed, 30 open, 35 callable tools, model/tool framework evaluations. GPL-3.0 release excludes third-party competition statements and data from relicensing. Do not treat code licence as data licence.
Ambig-DS https://arxiv.org/abs/2605.09698 directly evaluates paired task-framing ambiguity and clarification. ACED-Bench https://arxiv.org/abs/2610.14381 evaluates scientific evidence acquisition and objective decisions in formal causal worlds. Deng et al. ICML 2026 https://proceedings.mlr.press/v306/deng26l.html already trains clarifiers based on information gain. Existing sensitivity analysis https://academic.oup.com/jrsssb/article/86/5/1312/7642824 computes worst-case p-values. No claimed novelty of ambiguity detection, clarification, decision trees, set-valued inference, or exact tests. Distinction remains candidate only; no method beats exhaustive enumeration under the same certified candidate set.

## Source rights triage
agridat 1.27 MIT + file LICENSE at package level; cite original data sources, verify third-party terms and assignment law per trial. https://kwstat.r-universe.dev/agridat/doc/manual.html . Five previous development candidates retain prior holds. Four additional source candidates have explicit CC0 in Dryad repository documentation:
https://doi.org/10.5061/dryad.pg4f4qs3c (conservation agriculture, RCBD, repeated sampling);
https://doi.org/10.5061/dryad.r4xgxd2qc (plant responses to mass mortality, blocked factorial, subsampling);
https://doi.org/10.5061/dryad.66t1g1kdv (snow addition/grazing, eight blocks, four treatments);
https://doi.org/10.5061/dryad.k0p2ngfp3 (drought/nitrogen, randomised subplots).
Metadata/abstract/README exposure only; no raw datasets acquired. Exact binary contrast, assignment probability law, assignment-unit mapping and reproducibility unverified. Multi-arm randomisation, interference, repeated measures and subsampling require explicit treatment; don't simply permute rows. All nine are development candidates, zero qualified independent studies. The 150-study planning figure is conditional on assumed discordance/effect, not a demonstrated source count or universal target.

## Critical remaining gates
1. Original author-owned contribution distinct from Ambig-DS, P-Bench and ACED-Bench, with falsifier and clear comparator.
2. Full competing task inventories and rights, current source versions and model exposure. 
3. Actual eligible independent studies and justified assignment laws, approved data-use scope and source deduplication.
4. Independent reference/adjudication and custodian approval, frozen primary analysis and models, separately justified safety/efficacy targets, attainable support check.
No re-opening Sprint 53 or other failed campaigns. No 253 protected PhenoLeaf-TS payloads. No native qualification release. No manuscript text or submission action. No new GPU jobs. Historical percentage unchanged; mathematical and source documentation tasks progress, not original contribution or independent evaluation. 
