# C1 decision and second independent research challenge (2026-12-03)

Internal AI-assisted research record, not submission prose. No new experiment or data release.

## Verified result
Runner commit 420f19c2e095cde52db3b2c0ab5609bee038d882. Plato completed both source screens, receipt 68e5a66bfb9807c2056fcd9f7fd8181d35bc287fd6b3b3b121c1b35f30aeca1d. ReLeaf 60/60 deterministic session representatives, 18/24/18 fit/cal/test. CanolaTrack 145/147 eligible training plants, 43/58/44. 200 overlapping resplits per source. No fresh evaluation data or LLM episodes. No H1 or H2 usable affected rules; both STOP_C1_ON_THIS_SOURCE.

| Source/rule | Unconditional joint miss | Local scaled miss | Swap miss | Swap finite fraction | Median finite swap radius ratio |
|---|---:|---:|---:|---:|---:|
| ReLeaf random | .08625 | .09 | .08625 | 1 | 1 |
| ReLeaf top5 | .137 | .103 | .024 | .399 | 2.333333 |
| ReLeaf test80 | .147503 | .110337 | .017422 | .308943 | 2.333333 |
| ReLeaf fit75 | .135187 | .102589 | .018217 | .380633 | 2.333333 |
| ReLeaf discordance | .05375 | .06875 | .02375 | .28125 | 1.656589 |
| Canola random | .081111 | .08 | .081111 | 1 | 1 |
| Canola top3 | .036667 | .031667 | .028333 | .345 | 1.297788 |
| Canola test80 | .071429 | .067841 | .078278 | .942596 | 1 |
| Canola fit75 | .072741 | .065945 | .081047 | .974578 | 1 |
| Canola discordance | .111111 | .110556 | .07 | .845556 | 1.523946 |

All local-scaled intervals finite. ReLeaf maximum joint miscoverage .147503 versus fixed H1 .15, not a pass. ReLeaf finite-only swap miss top5 .060150, test80 .056391, fit75 .047859, discordance .084444; these do not establish a conditional guarantee given finite output. Known-rule JOMI ties swap by construction. Local scaling adequate descriptively, not a proof of selection-conditional validity. No conclusion about actual agent selection from these rules. Honor stop criterion; no G2 agent probe or replay optimisation under this hypothesis. Preserve all source receipts; do not change rule thresholds, resplits, selection families or primary score to rescue C1.

## Analytic planning result (not novelty claim)
For independent continuous identically distributed selection scores, fixed slot j, top-K among m test units with K<m, n independent calibration units, condition on j selected. Let T be the K-th largest score among other m-1 test units on the probability-integral-transform scale. Before conditioning T ~ Beta(m-K,K). Selection weights by 1-T, so after conditioning T ~ Beta(m-K,K+1). Given T, the number R of calibration scores that would preserve j's selection is Binomial(n,1-T). Thus R | selected ~ BetaBinomial(n,K+1,m-K), with E[R]=n(K+1)/(m+1). A nonrandomized standard conformal order-statistic threshold at alpha=.1 is finite exactly when R>=9 (assuming finite scores). This is a consequence of ordinary order statistics and established JOMI, not a general distribution-free impossibility result. Calculation using scipy.stats.betabinom.sf(8,n,K+1,m-K):
| m | K | n | expected R | P(finite) | min n for P>=.9 |
|---:|---:|---:|---:|---:|---:|
|18|5|24|7.578947|.372712|52|
|44|3|58|5.155556|.149006|238|
|47|3|100|8.333333|.427262|254|
|120|10|120|10.909091|.683185|172|
Continuous model not applicable directly to discrete tied counts or dependent observations. Actual finite fractions .399 and .345 for the first two designs are descriptive, not a theorem check. No proposed general lower bound on all inference procedures. Rank certification is also distinct from certifying the measurement of a selected unit. Related work: Jin and Ren, https://doi.org/10.1093/jrsssb/qkaf016; Fermanian et al., NeurIPS 2025, https://arxiv.org/abs/2501.11384. Neither rank inference nor top-K selection correction should be claimed novel.

## Second research challenge
Keep IJCAI 2027 ambition; change scientific problem rather than lower evidence standard. The previous directions have encountered conventional comparators, null effects, or infeasible validation. An independent researcher should propose a new computationally grounded problem whose difficulty persists after strong conventional methods. Do not propose another calibration shape, confidence selector, graph closure, C1 gate relaxation or an expensive agent wrapper as novelty.

Require three distinct research problem classes, at least two outside post-selection/conformal inference. For each: specific missing capability, real source and exact unit/observable/target/action, objective reference, adversarial prior art, analytic counterexample showing where conventional methods fail, tiny prospective development falsifier, pre-specified effect and precision rationale, fresh eligible test plan, actual compute estimate, permissions, and what is still unknown. A benchmark-only route needs substantial new capability coverage, not a collection of old experiments. Prioritize genuine tool-dependent scientific decisions, not linguistic templates. Do not fabricate new data, a theoretical result or prior-art clearance.

Use the existing evidence bundle 60461c636847ead89910a2d1635f9a31bcb1d7c17a6ba4f0ef54fe4a8cade6f5 and joint contrast receipt fd3b695c45458195e5e806201824997ac6491f8590fdb27a8228c3c48b7fd9dd as motivation only. ReLeaf evaluation and CanolaTrack validation are closed. 253 PhenoLeaf-TS candidates protected; source permission and checkpoint training lineage unresolved. Native 108-trial qualification remains gated. No qualified biological review available immediately. Published-annotation agreement is not independent biological validation. Keep actual agent runs separate from replay and simulations. No claim of IJCAI acceptance, no manuscript-ready AI prose. A credible outcome may be a new primary contribution, a properly validated benchmark, or evidence that no feasible IJCAI submission exists. The North Star is scientific quality and acceptance potential, not unconditional submission.
