# 3 December: joint contrast result and submission decision
Internal AI-assisted research record, not submission prose. Human authors must verify and determine the contribution. No new execution approval.

## Completed evidence
Joint contrast runner 3fe8bf8f33c12aa105d235e54b4bb40921bac83d; source SHA 47a985150d499d3aac21b52bbbec3cb7b86c8cd82fc6aefe5bbde3ce48a267e8; receipt fd3b695c45458195e5e806201824997ac6491f8590fdb27a8228c3c48b7fd9dd.
Training-only registered frame histogram 26:1, 30:1, 31:145. Fixed 26 observation-rank grid (not equal elapsed days), 325 contrasts and 26 endpoints per plant. Fit 50/50, calibration 50/50, check 45/47 complete. No validation payload, RGB, GPU or provider calls.
| Method | complete-plant covered /45 | registered covered /47 | mean contrast width |
|---|---:|---:|---:|
| Marginal per contrast |13|13|1.7784615385|
| Joint endpoint |44|44|8|
| Joint uniform |44|44|6|
| Joint scaled |44|44|6|
| Covariance ellipsoid |45|45|8.4736141781|
| Graph closed |44|44|6|

Marginal individual contrast coverage .9699145299; joint event includes endpoints and contrasts, not contrasts alone. Uniform joint individual contrast coverage .9999316239. Graph closure tightened 0/325 contrasts, reduction vs best eligible baseline 0%, gate false. No more variants on these exposed data. The result is a development demonstration of multiplicity, not evidence of a novel method or independent generalisation. Detector training exposure remains likely. The 45 complete plants and 47 registered plants are the relevant denominators, not the 14,625 individual contrasts.

## Contribution decision
Do not claim generic joint coverage or the graph algorithm as new. Simultaneous functional conformal prediction predates this study: Lei, Rinaldo, Wasserman (2013), https://arxiv.org/abs/1302.6452; Diquigiovanni et al. (2022), https://doi.org/10.1016/j.jmva.2021.104879. Scientific agent verification already overlaps DISCERN https://arxiv.org/abs/2609.33357 and SciValidityBench https://arxiv.org/abs/2610.34767. These are abstract-level prior-art checks, not an exhaustive novelty review.
Retire the graph candidate. All four proposed main method routes (model selection, task-specific risk gating, direct contrast calibration, graph closure) have failed their designated scientific advantage criteria. The local extract/verify result ties an exposed lexical comparator. Do not relabel the negative tests as a positive new method.
Potential benchmark-first contribution: measure the mismatch between callable vision tools and numerical claim validity under multi-quantity and multi-request analysis. Distinctive evaluation target, NOT established novelty. A paper must either demonstrate a genuinely new benchmark with an independent, useful evaluation and strong baseline coverage or be retargeted. The existing studies are heterogeneous, not one unified benchmark. No claim of end-to-end agent efficacy.

## Evidence-to-section map (author notes only)
1. Motivation: 94/245 ReLeaf crop disagreements for 10% area/2 count agreement with published annotations. Tolerances exploratory.
2. Measurement reliability: frozen ReLeaf policy results and post hoc cost grid. Task vs shared ridge contrast interval crosses zero. 119 incorrect reports avoided at cost of 100 correct reports withheld vs always.
3. Claim admissibility: local Gemma direct 62/128 vs extract/verify 128/128, exposed lexical 128/128. Constructed development labels; no independent adjudication. Separate from measurement study.
4. Derived quantities: frozen CanolaTrack validation 33/37 direct vs 37/37 propagated count interval coverage, 2 vs 4 width; gate failed. Footprint 31/37 vs 36/37, not projected leaf area. Post hoc cancellation 0% count, 1.28% footprint.
5. Multiple requests: joint contrast table above; official training only. Known multiplicity phenomenon.
6. Limitations: no native agent efficacy, no independent biological reference validation, no checkpoint independence guarantee, incomplete reviews, exposed cohorts. No new confirmatory use of ReLeaf or CanolaTrack validation. Keep PhenoLeaf-TS protected until independently justified release.
7. Reproducibility: consolidated evidence bundle receipt 60461c636847ead89910a2d1635f9a31bcb1d7c17a6ba4f0ef54fe4a8cade6f5; joint receipt above. Preserve code, receipts, provenance, all failure denominators.

## Hard decision
By 4 December, human authors choose a defensible benchmark contribution and specify what fresh evidence actually makes it new, or explicitly defer IJCAI. Do not launch further speculative candidate-method sprints. A fresh test is contingent on this decision, not automatic.
Current main-track abstract deadline January 4, full January 11, 2027 (official main track call). AI4Science landing page indexed but full call not retrieved reliably on Dec 3; verify scope, deadline and policies before venue choice. IJCAI generative AI policy https://ijcai.org/generative_ai_policy/ applies. Internal planning notes and research outputs must not be passed off as author-written submission prose.
