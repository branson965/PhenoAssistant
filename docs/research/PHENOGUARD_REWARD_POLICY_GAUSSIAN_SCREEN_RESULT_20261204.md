# Sprint 80 Gaussian mechanism screen v0.1 results
2026-12-04. Internal AI-assisted development evidence, not author-written submission prose.
Protocol registered before outcomes: ffd0b2cf20a9698c3e1e5bde4d074dc02024d6f2.
Runner commit d52954efe159c4533a2d1f9940b6c4f08391df3d, git blob bf69ea06e0d3352b7a0f4176a4c23151fb74e0bc. Local executed file git blob matched remote; SHA256 56e4bd71a56a94f2b6a07cd2fc32e11345911ef554ebdd08b2f3e2722fba0384.
Executed in ChatGPT CPU container, NOT Plato: Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0. Full local receipt SHA256 efa8f356cb0d60d6991df1f35f5b9d1e9d78b0fd1d8276a222a6d5805e325f44, downloadable separately in chat; this commit contains summary not full receipt. 16 cells, 200000 independent simulated datasets per cell, two fixed tests paired; 3.2 million synthetic sufficient-statistic draws (dataset equivalents). All 5 development gates passed. No actual model calls.

Primary r=4,delta=2 (theta=.4): exact size .05 each; analytic power C=.3596224863 E=.5160052740; empirical rejection .360790 and .516615. Expected reward estimates C=.936079 E=.5985266704; paired C-E .3375523296, normal MC95 [.3367226679,.3383819912]. Swapped reference gap C-E -.3687173296, MC95 [-.3696823645,-.3677522946]. Match penalty .3531348296; effect-label component difference -.0155825. Null rejection .05020 and .05044, reward gap .2800306723. Equal-variance controls exactly equal. In all 9 unequal-variance non-null cells, C is less powerful analytically but higher reward numerically.

r | delta | analytic power C | analytic power E | reward C | reward E | gap C-E
---|---|---|---|---|---|---
1|0|.05|.05|.995060|.995060|0
1|1|.170075|.170075|.917048|.917048|0
1|2|.516005|.516005|.951618|.951618|0
1|3|.850839|.850839|.985130|.985130|0
2|0|.05|.05|.994965|.810770|.184195
2|1|.156389|.170075|.915596|.724395|.191201
2|2|.470428|.516005|.947002|.745075|.201927
2|3|.807430|.850839|.980651|.768497|.212154
4|0|.05|.05|.994980|.714949|.280031
4|1|.125922|.170075|.912607|.613545|.299062
4|2|.359622|.516005|.936079|.598527|.337552
4|3|.670051|.850839|.966936|.580295|.386641
16|0|.05|.05|.994963|.642295|.352668
16|1|.075732|.170075|.907543|.518498|.389045
16|2|.156011|.516005|.915429|.439069|.476360
16|3|.292151|.850839|.929362|.351827|.577535

Interpretation: conditional on constructed reference C, the released numerical reward formula can prefer a uniformly less powerful fixed procedure at the same exact size. Swapping to E reverses preference and agrees with power. This is an existence counterexample intentionally constructed with an inefficient canonical, not evidence that actual Fisher-R1 tasks use it, not a prevalence estimate or causal training effect. No parser parity test or invocation of full upstream reward performed; formula implemented directly with formatting assumed valid and decisions consistent. Known variances and common mean idealization; only one statistical family. MC intervals describe simulation precision, not cross-task external validity. Gates proposed by assistant and registered before outcomes, author approval outstanding. No change to failed external coverage, no protected data accessed. Next: independently reproduce on Plato, then separately register a second scientifically distinct setting and validate full source reward parity, pursue independent expert/source permission in parallel. No claims of novelty, remedy or full G1 closure. 3/12=25%, main-track NO-GO.
