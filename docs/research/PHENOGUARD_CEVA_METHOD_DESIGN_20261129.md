# CEVA: claim-conditioned evidence value with independent audit
Date: 2026-11-29. Candidate design v0.1, NOT frozen protocol, novelty established,
approval, or performance evidence. Separate from the 22-file Phase 7 freeze
and the registered 108 Phase 8 qualification trials. IJCAI submission remains
the objective; a method win is a hypothesis, not a condition on submission.

## Nearest-work screen (primary links)

- PPI (Angelopoulos et al., Science 2023): https://www.stat.ubc.ca/~john/papers/AngelopoulosScience2023.pdf
  Predict-then-correct is established, not a contribution.
- Active Statistical Inference (ICML 2024): https://proceedings.mlr.press/v235/zrnic24a.html
  Select reference observations with predictive error information. Implement
  uncertainty-based sampling and validate against a published setting.
- Robust Sampling for Active Statistical Inference (NeurIPS 2025):
  https://proceedings.nips.cc/paper_files/paper/2025/hash/6389470564214983604d1ac81631c2c5-Abstract-Conference.html
  Robust hedging between uniform and active sampling is established.
- Active Multiple-Prediction-Powered Inference (2026 preprint):
  https://arxiv.org/abs/2605.08429 ; MultiPPI https://arxiv.org/abs/2603.27414
  Joint predictor/label cost allocation and correlation structures already
  studied. Different action type is not proof of novelty.
- Pro-Active Inference (2026 preprint): https://arxiv.org/abs/2610.34681
  Adaptive prediction updates from queried labels plus valid inference are
  already studied. Do not claim priority for adaptation and correction.
- Multivariate multi-objective stratified sampling:
  https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0167705
  Minimax multi-target allocation predates this project.
- Acquisition Conditioned Oracle (ICML 2024):
  https://proceedings.mlr.press/v235/valancius24a.html
  Learned non-greedy acquisition is established.
- Goal-driven Bayesian optimal experimental design (2026 preprint):
  https://arxiv.org/abs/2605.26093 ; targeted active learning for Bayesian
  decisions: https://researchportal.helsinki.fi/en/publications/targeted-active-learning-for-bayesian-decision-making/
  Decision utility and robust goal-aware acquisition are established.
- Multiparameter optimal two-phase designs (2026):
  https://onlinelibrary.wiley.com/doi/10.1002/sim.70786
  Multiple targets and adaptive survey designs are not new in themselves.

This is a source-level screening of abstracts/descriptions, not a comprehensive
full-text priority audit. Before Phase 2 closes, read nearest methods' actual
objectives, assumptions and code, and record direct equivalence or distinctions.
Do not describe an adapted baseline as faithful reproduction unless checked.

## Scope and testable candidate

Finite cohort of identified plants, repeated observations grouped by plant.
Two initial measurable targets: projected pixel fraction and visible annotated
instance count. At most one predeclared endpoint or paired endpoint change per
plant for each primary analysis. No physical area, biomass, causal effect or
superpopulation claims without requisite evidence. Claim k is a fixed linear
contrast theta_k = sum_(i,m) w_kim y_im, with threshold delta_k and signed
direction. Coefficients, units, claim families, target groups and thresholds
defined without test outcomes. For changes use endpoint pairs as a unit;
account for all requested annotation costs. Claim portfolio K fixed before
acquisition. No adaptive claim selection after seeing references.

Verification actions reveal area, count or both for a particular plant/unit.
Joint reveal allowed only when both references actually exist and defined
measurement semantics match. Costs integer positive, fixed before testing;
hypothetical units (e.g. 2,1,3) not measured labour. Include discounted joint
and additive cost sensitivity specified prospectively. Every action is
charged once, deduplicate observations; all methods share the same menu.
No annotations fabricated; use a private simulated oracle returning requested
cells only, all test references unavailable to policy and fit paths.

Candidate difference to test, not assert: combine a development-trained
joint residual model, portfolio-conditioned lookahead utility, and a
protected fixed-budget audit. The proposed policy estimates the incremental
value of the same verification for several claims and the unobserved
measurement on the same unit; under shift, hedges against unreliable
residual transfer. The competing goal-driven and multiparameter design
methods must be given the same learned residual forecasts, action set,
cost and claim portfolio. If the proposed policy collapses to them, narrow
the hypothesis or remove novelty claim.

## Algorithm v0.1

1. Fix a development-only ensemble of joint residual predictors on observable
   features (initially simple ridge mean, shrinkage covariance, group-bootstrap
   ensembles; no neural model necessary until this demonstrates value).
   Fit grouped by plant/source, not frame. Each ensemble member models
   residuals y-f and their cross-measurement dependence; condition on pilot
   observations using fixed conditional regression. A zero-covariance
   version is an ablation. Fit preprocessing on development only. No
   guarantee of transfer under shift; reserve audit does not rely on model
   correctness for unbiasedness.
2. Compile a portfolio into fixed coefficients w, direction and threshold,
   with unknown/unidentifiable claims rejected/clarified separately. Structured
   reference compiler first; natural-language compiler tested independently.
3. Choose a fixed protected audit allocation before pilot selection
   (per measurement and prespecified stratum, min two remaining observations
   when possible, census when fewer; reserve enough budget for worst-case
   audit costs). Infeasible budgets reported, not dropped selectively. No
   adaptive stopping in v0.1. A budget fraction chosen on development, locked
   for all matched-envelope variants; also compare standalone statistical
   baselines allowed to use the entire budget optimally.
4. On each pilot step, score feasible actions by common-random-number
   simulated rollouts from each residual ensemble member. Simulate acquired
   cells, condition forecasts for unobserved cells, and simulate the fixed
   final audit and common verdict rule. Never consult actual unrevealed
   references. For each model scenario s, estimate utility U_s(a): fraction
   of correctly resolved simulated claims minus a fixed penalty for wrong
   resolutions (insufficient gets zero). Use the same simulated worlds
   for no-action and alternatives. Score min_s [U_s(a)-U_s(no action)] /
   cost(a) initially, compare ensemble mean and conventional variance/VOI.
   Use a fixed lookahead depth 1, then depth 2 only as prespecified
   development candidate. Greedy may be suboptimal; no optimality claim.
   Tie-break by stable IDs; terminate pilot when no affordable positive
   action remains (report unused budget and offer identical option to
   comparators). A joint action may reveal two cells; value is measured on
   portfolio once, not by summing independent marginal rewards.
5. After pilot is complete, freeze updated proxy g, all revealed pilot
   cells A, and audit allocations. For each measurement/stratum h, sample
   n_h uniformly without replacement from remaining R_h, independently
   across strata and measurements conditional on pilot. Overlap is allowed;
   charge actual separate action costs, no opportunistic audit discounts in
   v0.1. Match audit rule in all pilot-policy comparisons. No audit outcome
   used to fit g, choose n_h, revise claims or select further pilot actions.
6. Final correction and verdicts only via common estimator, never LLM
   confidence. No inference guarantee for unsupported targets or wrong
   formalisation. Distinguish finite cohort inference from generalisation.

## Exact conditional expectation

For claim k define z_i = w_ki (y_i-g_i) on a measurement-specific
stratum h (w absorbs contrast normalisation). Given the full pilot history,
R_h has size M_h and the frozen g is fixed. Estimate:

 theta_hat_k = sum_{cells in A} w_ki*y_i
             + sum_h [ sum_{i in R_h} w_ki*g_i
                        + (M_h/n_h)*sum_{i in S_h} z_i ].

For nonempty R_h require 1 <= n_h <= M_h. Conditional expectation of
each sample sum is n_h/M_h times its full residual sum; therefore
E(theta_hat_k | pilot)=theta_k and unconditional unbiasedness follows.
This is an elementary survey difference estimator, NOT claimed novelty.
With independently drawn S_h, conditional variance is
sum_h M_h^2*(1-n_h/M_h)*S^2_{z,h}/n_h. Replace S^2 with sample
variance for n_h>=2; census term zero. For distinct claims sharing
the same audit draw, covariance uses sample covariance of their weighted
residuals. No independence claim for portfolio verdicts. Unbiasedness
does not imply calibrated normal intervals, safety under optional stopping,
or correct semantic interpretation.

v0.1 reporting: exact point estimator and variance tests; development
calibration of fixed-sample t/normal approximation and empirical coverage
under heterogeneous residuals. Any finite-sample guarantee must instead
use a justified bounded-residual design interval (e.g. conservative
Hoeffding/union bound), with predeclared bounds from measurement definitions,
not the observed test max. Pixel fraction is bounded [0,1]; count needs
a defensible bound or clearly labelled approximation. Do not promise
95% exact intervals from unbiasedness. Choose common interval and
multiplicity rule on development before held-out access; if coverage
fails, no confirmatory verdict claim. Threshold crossing:
lower > delta => supported; upper < delta => contradicted; otherwise
insufficient, with direction oriented by w. Equality is insufficient.
Full-reference finite-cohort theta supplies truth; avoid causal language.

## Falsification, competitors and cost

Primary candidate: paired correct resolution fraction at a fixed budget,
with prespecified false-resolution and coverage safety gates; secondary
point-estimate RMSE, interval width, coverage, correct resolution/cost,
and failure/abstention. +10pp resolution and >=25% cost reduction are
stretch goals, not achieved or locked thresholds. Use group/source-aware
analysis; repeats describe stochastic acquisition conditional on cohort,
not independent plant or source replications. Power from development only.

Required: uniform, stratified/Neyman, shared and per-target learned risk,
active and robust active inference (published or transparently adapted),
strong claim-conditioned variance optimisation, nominal Bayesian VOI,
same robust rollout without cross-target conditioning, standalone
multiple-target design, no-verification and full reference. Use same
predictor/diagnostics and cost; compare standalone published inference
on compatible estimands, with adaptations labelled. Agent and no-agent
comparisons separately on natural-language claims. No SOTA claim without
direct competitive evaluation. Test nearest competitors before expensive
policy training. If no incremental benefit on development groups, do not
scale a weak policy; refine on development with dated changes, preserve
negative outcomes. Never tune against locked evaluation outcomes.
 
## Immediate execution

T01 source screen done, full-text nearest-work audit outstanding.
T02 formal candidate and elementary estimator derivation done; independent
statistical/method review and empirical development feasibility outstanding.
T03 audit 255 nominal unused PhenoLeaf-TS sequence identities, training
overlap, licence, available count/area definitions, and isolate references
before new prediction outcomes. No test images processed here.
T04 implement identical-interface strong conventional allocation first.
T05 develop joint residual/rollout policy only on 95 previously exposed
plants, grouped by source/genotype/tray as appropriate. Avoid treating
189 frames as independent. Candidate can be rejected on development.
T06 exact enumeration and synthetic coverage tests; no GPU needed for
estimator correctness or basic allocation. GPU pilot only after approved
prospective split and successful development gates. No paid calls, no
new scientific execution authorization, no modification of existing
trusted fixture or runtime pins.

## Phase 2 exit requirements

Source-level screen, formal candidate and comparator contract are
documented. Full-text equivalence audit, development viability test,
independent statistical critique, and supervisor scope acceptance remain.
Phase 2 is not complete merely because this note exists.

## Follow-up closer reading and mathematical sanity check

AM-PPI v1 sections 3 and 5 target a scalar population mean, optimise
predictor routing and gold-label sampling under an expected query budget,
and minimise variance. CEVA instead proposes fixed finite-cohort contrast
portfolios and heterogeneous partial reference actions with exact
pathwise costs. This difference identifies a testable scope, not a proof
of novelty. https://arxiv.org/html/2605.08429v1

GoBOED v1 sections 2.2/3.1 directly minimise expected robust downstream
decision cost, instantiated in single-step nonadaptive design with convex
decision layer. CEVA's sequential pilot, discrete joint reference actions
and protected design-based audit are candidate distinctions; its robust
claim utility is not independently novel. Include decision-aware rollout
comparator with same posterior/action menu. https://arxiv.org/html/2605.26093v1

Pro-Active Inference October 2026 abstract already describes without-
replacement label selection, online prediction updates, finite-sample
unbiasedness and asymptotic inference. Full-text HTML retrieval unavailable
in this screening session; do not claim full-text equivalence audit complete.
A compatible PAI comparison is necessary (separate target adaptations
explicit). https://arxiv.org/abs/2610.34681

Executed a tiny synthetic exact enumeration locally (not Plato): six
plants, two strata of three, two targets. y = [[.20,3],[.35,5],[.28,4],
[.64,9],[.51,8],[.70,10]]; f = [[.18,4],[.30,4],[.34,4],[.70,7],
[.58,8],[.61,9]]. Pilot observes plant 0 count, chooses area plant 1
if count residual negative else plant 2; adjusts proxies by .02 and .5
times observed count residual for area and count respectively. One
uniform draw from each measurement/stratum remaining pool, all 36
possible combinations enumerated. Finite-cohort group difference
truth [.34,5]; exact enumeration mean [.34,5] (floating errors
3.33e-16 and 8.88e-16). This checks one conditional pilot history only;
does not evaluate variance estimation (one draw per stratum), confidence
coverage, policy superiority or real scientific data. Full synthetic
coverage tests remain T06.


## Development execution update: statistical checks and allocation screen

Researcher-reported metadata eligibility receipt SHA256
1fcba6d87a6363292376288744a1cd90cecc11a3839bb28e472424c029d8f46c.
318 plant sequences, 63 development, 2 additionally exposed during source
inspection, 253 candidate unexposed groups across 21 genotypes, no size/CRC
duplicate suspects relative to excluded groups. These are candidate groups,
not an approved test split or evidence of checkpoint training independence.

Synthetic core receipt SHA256
5443347df5a1ad23431e7c24ece1f1a44d2aa52e982358907561b9df49e0c35a;
script SHA256 dfa74035f91a4da68a839f814e453cf82cd0b668af4fc4fc90d624ee05182d6c.
324 exact combinations, maximum absolute bias 5.551115123125783e-16,
maximum covariance discrepancy 6.938893903907228e-18, four fail-closed
checks passed. 18,000 Monte Carlo repetitions, 2,000 per scenario/budget.
Bounded simultaneous empirical coverage 1.0 in all nine configurations,
but mean widths extremely conservative (area contrast width 1.7333,
1.4, .8667 as audit per pool 3,8,16 increases). Worst marginal normal
coverage per budget: ordinary .874,.9255,.94; group bias .8745,.922,.938;
rare outliers .751,.815,.8695. Normal intervals cannot substantiate a
95% coverage claim. Preserve both failures; no test data tuning.

Candidate established replacements to investigate before a claim-resolution
campaign: Waudby-Smith and Ramdas, Confidence sequences for sampling without
replacement, NeurIPS 2020 (https://arxiv.org/abs/2006.04347); Estimating
means of bounded random variables by betting, JRSS B 2024
(https://doi.org/10.1093/jrsssb/qkad009); Shekhar and Ramdas, Tighter
Confidence Intervals under Without Replacement Sampling via Empirical Rate
Functions, 2026 preprint (https://arxiv.org/abs/2603.14423).
These are existing techniques, not novelty. Applying to fixed weighted
residuals requires valid predeclared range, proper stratified combination
and multiplicity, and development-only usefulness checks. No guarantee
that they yield useful intervals at our small budgets. Pro-Active Inference
(https://arxiv.org/abs/2610.34681) remains a close acquisition competitor.

Development variance-surrogate screen script committed 849f06f; Slurm
65460 submitted, pending at reported snapshot. Three seven-genotype folds,
21 plants per test fold, one middle frame per plant, six policies, three
budget ceilings 24/36/48 hypothetical units, 128 repeats; 6912 planned
evaluations. Full separate-measurement verification costs 63 units per fold,
so ceilings are approximately 38%,57%,76%, not low-budget evidence.
All policies use common correction; compare realized costs, fold/target
errors and common audit draws. Repeats are not independent biological
replications. Claim variance independent policy disables covariance in
acquisition scoring only; proxy conditioning is common across pilots.
The robust minimum-improvement surrogate can collapse to the independent
policy when its zero-correlation member is limiting. Do not attribute a
win to robustness without distinguishing action schedules; no shift
robustness test here. No result observed; no post-submission change to
script or frozen evaluation. This is a variance feasibility screen, not
the full CEVA rollout or a faithful published active-inference benchmark.
Do not launch held-out predictions or further variant searches simply to
obtain a positive result. Await terminal report before deciding next
development experiment. Original freeze verified 22 files, aggregate
25a6865458f29d5a91000de0cbca3dea8c1773cca8701af5f50f155205a6a294.
Independent review and all registered live-agent approvals remain open.


## Development tournament outcome and decision gate (29 November 2026)

Researcher-reported Slurm 65460 COMPLETED 0:0 on pietro, elapsed 46s,
no stderr, all three grouped folds complete. Report SHA256
1a0b3d72f05d1efc73beabe0568560c1ad5ff4f6ac04f9fc0c102227dbe72be1.
6,912 policy evaluations, NOT independent specimens. No GPU or provider
calls. 63 already exposed middle-frame plants; 253 candidate test plants
not accessed by this experiment.

| Policy | Budget 24 | Budget 36 | Budget 48 |
| --- | ---: | ---: | ---: |
| audit_only_optimized | .0527115682 | .0134580681 | .0077290698 |
| random_pilot | .1468830975 | .1048229980 | .0745767926 |
| residual_risk_pilot | .0951737545 | .0175829662 | .0109785667 |
| claim_variance_independent | .0690418689 | .0174084937 | .0117478129 |
| claim_variance_joint | .0690418689 | .0176210693 | .0117720498 |
| robust_joint_variance | .0690418689 | .0174084937 | .0118060870 |

Metric equal-fold normalized RMSE; smaller better. Audit-only wins at
all ceilings; actual mean costs 24,35,47 for audit-only, independent,
joint and robust. Robust relative excess RMSE approximately 31.0%,
29.4%,52.7%. No claim of statistical significance. Random cost 24,36,
47.9921875. Residual-risk cost 24,35,47. Joint offers no observed
advantage against independent; robust ties independent at two budgets
and is worse at third. Do not hide negative outcomes or report only
comparisons to random. This is a negative variance-surrogate screen,
not a test of the full claim-utility rollout candidate.

Code inspection: pilot variants reserve exactly 2 audit cells per
stratum/measurement while optimized audit-only jointly chooses audit
sizes. This is a structural budget allocation disadvantage to diagnose,
not evidence of a bug or cause of loss. Schedules use predicted variances,
not observed pilot values: proxy updates occur after all pilot actions
are selected. Thus the screen does not test outcome-adaptive acquisition.
Both joint and independent use the same post-pilot covariance proxy
conditioning, so comparison isolates acquisition scoring, not entire
cross-target mechanism. Robust scenario set includes zero covariance
and can collapse to independence. Additive costs give no joint discount.
No novel guarantee from the shared elementary estimator. Current
interval utility/coverage gate remains failed.

Next: a single read-only diagnostic of saved per-fold/per-target errors,
reconstruction of fixed action schedules and reserve allocations using
identical original code/config; do not query new truth, tune, or execute
new policy variants during this diagnostic. Then decide whether one
substantive development-only full claim-conditioned candidate is justified,
with audit budget jointly optimized and equally available to comparators,
real outcome-adaptive updates, predeclared heterogeneous claim targets
and valid uncertainty evaluation. Strong conventional decision-aware
allocation remains a necessary comparator. If no distinct mechanism or
development feasibility survives, stop that candidate and select a
different method before untouched evaluation. IJCAI submission remains
mandatory; method success must not be asserted in advance. No changes to
frozen labels, trust pins, or qualification approvals.


## Failure diagnosis and bounded follow-up

Researcher-reported schedule reconstruction receipt SHA256
959cb849160354ef35da2134091cd43eb431a5f3991d22c3c3475d7b276fe1d2.
Shrunk area/count residual correlations .0068459, .1718934, -.0751765.
All folds: at budget 24 audit-only uses 4 area and 16 count audit
cells; pilot variants use 12 targeted count, 4 random count, 4 random
area. At budget 36 audit-only uses 7 area and 21 count, pilot variants
3 targeted area and 17 targeted count plus 4 random area and 4 random
count. At 48 analogous totals 13 area and 21 count, with pilot variants
9 targeted area and 17 targeted count plus 4 each audit. Count is a
census at 36 and 48, hence larger-budget gap is area estimation. Weak
cross-target correlation and fixed audit design are plausible causes;
no causal attribution without intervention.

Follow-up script c83e712 (ceva_adaptive_transfer_v02.py): one bounded
development estimation feasibility cycle on same 63 exposed middle
frames. Prespecified group residual covariance estimated using training
only out-of-genotype residuals, shrunk ICC, no cross-target covariance.
Exact integer DP optimizes common audit variance surrogate. At each step
compare best immediate pilot acquisition followed by optimized audit
with stop-and-audit at remaining budget. Stop unless expected improvement
positive. Real queried residuals condition proxy; adaptive variant
additionally applies fixed clipped innovation-based covariance scaling
within genotype/measurement. Compare original audit-only (same seed,
expected numerical replay), group audit-only, audit-aware independent,
group nominal and group adaptive. Same costs, budgets, estimator and
test folds as v0.1; same random audit priorities across policies and
original experiment; priorities not used by acquisition. No test claims
or held-out references opened. Test DP versus original exhaustive solver.
128 repeats, 5760 planned evaluations. This is a partial mechanistic
screen for whether within-group transfer and adaptive resource allocation
have enough value to justify full claim-utility rollouts, not a test of
claim-resolution, exact confidence coverage, or an established novel
algorithm. If group adaptive selects no pilot, record collapse; no
repeated sweeps to force improvement. If no credible gain over optimized
audit-only, stop this acquisition candidate pending a distinct idea.
If gains occur, assess per-fold/per-target/cost consistency and nearest
adaptive design equivalence before approving a new protocol. Independent
review, training overlap, interval utility and actual agent evaluations
remain unresolved. Original qualification gates unchanged.


## Bounded follow-up outcome and acquisition retirement (29 November 2026)

Researcher-reported Slurm 65463 COMPLETED 0:0 on pietro, 28s elapsed,
no stderr. Report SHA256
5c400502d2966105e127cdc0622c32ed82997be99c485d44fac93b266334a087.
5,760 planned policy evaluations completed (correlated repetitions on 63
previously exposed plants, not independent specimens).

| Policy | Budget 24 | Budget 36 | Budget 48 |
| --- | ---: | ---: | ---: |
| original audit-only | .0527115682 (v0.1; v0.2 line omitted by tail) | .0134580681 | .0077290698 |
| group audit-only | .0527115682 | .0139299652 | .0075174665 |
| audit-aware independent | .0549063094 | .0136797667 | .0076250433 |
| nominal group transfer | .0545739971 | .0141476532 | .0077015870 |
| adaptive group transfer | .0548134678 | .0141476532 | .0071207363 |

Adaptive relative RMSE reduction vs best audit baseline: about -4.0%,
-5.1%, +5.3% using the previous original baseline at 24; original
v0.2 budget-24 replay not visible in supplied tail. Realized mean costs
24,35,47 respectively for all displayed v0.2 methods. Adaptive pilot
costs 4, .6667, 5.3333. Improvement at largest budget is below prior
10% developmental ambition, at 47/63 full verification cost. Fold-wise
consistency not established. Preserve all outcomes; no third acquisition
redesign, no selection of only favorable budget, no SOTA claim.
Retire tested CEVA v0.1/v0.2 acquisition mechanisms as primary IJCAI
method candidates. Full utility rollout was never tested, so no general
impossibility claim. Shared correction core and optimized audit remain
usable controls. Original qualification gates unchanged.

Next research direction must be a distinct scientific hypothesis rather
than another pilot/audit parameter search. Candidate longitudinal
measurement correction: use repeated observations to improve requested
changes without target-cohort reference queries. Existing diagnostic
reported 26/63 early-late pairs with individually acceptable endpoints
but change error exceeding 10% of initial reference area; exploratory
threshold and denominator effects, not independent evidence. Existing
longitudinal image comparison and regression calibration are direct
competitors (https://proceedings.mlr.press/v227/kim24a.html,
https://www.nature.com/articles/s41746-020-0255-1,
https://pmc.ncbi.nlm.nih.gov/articles/PMC11735970/). Paired-error analysis
itself is already described (https://www.frontiersin.org/journals/imaging/articles/10.3389/fimag.2026.1976334/full).
Do not claim novelty for temporal features, smoothing, or direct change
regression alone. Before expanding this candidate, check development
feasibility against raw differences, endpoint residual calibration,
and direct pair regression, with equal input features, group splits,
and both area/count results. No new held-out data or training overlap
claims. Seek supervisor agreement on scope and independent protocol
review in parallel. Submission remains mandatory; no guarantee of
methodological advantage.


## Longitudinal feasibility result and GPU evidence screen

Researcher-reported job 65492 completed 0:0, pietro, 15 seconds, no stderr.
Report SHA256 1e0a884935b0bfe7bf641b117e51cf1c12e889ec7748a6f5811d8f4e8bb2d28c.
Early-late / all-interval normalized RMSE: raw .380001524/.369453477;
frame ridge .334689726/.348582004; sequence ridge .431566307/.420125815;
direct change .431566307/.420125815; joint level/change
.468905631/.452691798. Joint is approximately 40.1% worse than best
frame baseline for primary contrast. Direct and sequence linear models
are numerically equivalent in this setting; do not count as independent
corroboration. Frame calibration improves raw primary RMSE 11.9%.
Joint contrast objective retired as tested; no claim that all temporal
methods fail. No further loss weighting searches on these 63 plants.

Distinct GPU evidence screen 0788d78: pinned original Mask2Former,
63 exposed middle frames, five probes (identity, flip, rotation 90,
brightness .85/1.15), seven shards of nine plants, 315 planned forwards,
batch size one, threshold .8, no external provider. Identity count
and union pixel area must replay historical outputs exactly or score
blocked. All probe failures retained; no silent complete-case scoring.
Grouped three-fold comparison of uncorrected identity, uniform TTA
mean/median, identity-only ridge, generic union-IoU response ridge,
measurement-specific response ridge, full probe feature ridge.
Same observable base features, equal four added features for generic
and target-specific learners, full features stronger comparator.
Five passes versus one must be reported. No prospective data opened.
This is a feasibility study of new information, not a novel algorithm.
Plant TTA and certainty already studied by Gomes et al. CVPPA 2021
(https://www.cs.usask.ca/faculty/stavness/cvppa2021/abstracts/Gomes_24.pdf);
TTA uncertainty and downstream measurements Wang et al.
(https://pmc.ncbi.nlm.nih.gov/articles/PMC6783308/); downstream-aware QC
2026 (https://link.springer.com/article/10.1007/s10278-026-02156-y);
decision-aware matched inference budgets
(https://arxiv.org/abs/2610.21616). No novelty claim for TTA, consistency,
or task-specific regression. If useful signal exists, investigate
a distinct query-conditioned probe selection mechanism against
equal-cost fixed, uniform and learned baselines. Do not select test
probes after held-out outcomes. If no signal, stop this candidate too;
supervisor method selection by 3 Dec rather than indefinite cycling.
Independent approval, overlap and original agent gates remain open.


## GPU probe outcome and one matched-pass selection gate

Researcher-reported Slurm array 65494 and score job 65495 completed 0:0.
Seven shards on dart, elapsed seconds 27,26,19,18,18,18,20 (146 summed
allocated GPU-task seconds); score on pietro 12s. 315/315 successes,
no identity measurement drift (score gate passed). Processor warned that
id2label/label2id were ignored by image processor, not a terminal error.
Score receipt SHA256 b8ac695c2417198bd61186e673b981cef6692d81db980aa3f7aad0d70c84ca9b.
Report binds all seven shard hashes.

| Method | Normalized RMSE | Area fraction MAE | Count MAE |
| --- | ---: | ---: | ---: |
| identity | .3328525494 | .001922610 | .714285714 |
| identity ridge | .2796289336 | .001528424 | .665023093 |
| TTA mean | .2710597503 | .001935858 | .653968254 |
| TTA median | .2864113477 | .001942314 | .603174603 |
| generic probe ridge | .2960905901 | .001645148 | .707652622 |
| task-specific probe ridge | .2893082842 | .001588884 | .720953982 |
| full probe ridge | .3240934282 | .001873044 | .788154430 |

Mean TTA wins aggregate RMSE, approximately 18.6% lower than raw and
3.1% lower than one-pass ridge, but spends five passes. Task-specific
ridge beats generic ridge by about 2.3%, not identity ridge or mean TTA.
Area MAE favors identity ridge; count MAE favors TTA median; MAE ranking
does not imply RMSE ranking or a new method. No independent evidence.

Next gate script 7aebe27: reuse cache only. One target per query, mandatory
identity, exact pass budgets 1,2,3,5; primary development comparison at
three passes (post hoc choice before this run). Enumerate subsets and
mean/median/ridge aggregators. Three original outer genotype folds,
inner leave-genotype-out OOF errors for fixed shared, fixed target,
learned shared, and learned target action selection. Learned risks from
identity-only features, identical risk model for both learned selectors.
Uniform subset risk computed as expected loss, not averaged predictions
across subsets. Compare fixed-target and learned-shared competitors,
not just random subsets; report both targets and all folds. No claims of
sequential adaptivity, actual latency match, biological independence or
novelty. No GPU calls. A useful result requires a consistent advantage
over strong same-budget methods and a meaningful tradeoff versus
one-pass calibration. Stop if target conditioning provides no added
value; no iterative search across this cohort for a favorable budget.
Supervisor method-selection deadline remains 3 Dec; pursue independent
review and data/checkpoint overlap in parallel. No held-out inference
or live-agent release authorization.


## Matched-pass selection outcome and provisional method-selection decision (30 November 2026)

Researcher-reported job 65507 COMPLETED 0:0 on pietro, elapsed 2s,
no stderr. Selection report SHA256
fa12875f135a96430dd4b4ad26d9216c687f8af2624fdc0537a88eec0eb71f94.
Same 63 previously exposed plants, three outer genotype folds, nested
inner grouped training; no new GPU or provider use.

| Method | 1 pass | 2 passes | 3 passes | 5 passes |
| --- | ---: | ---: | ---: | ---: |
| fixed shared | .279628934 | .282827868 | .284561986 | .287459119 |
| fixed task | .279628934 | .282684396 | .283917311 | .287652297 |
| learned shared | .281978277 | .313611182 | .277275486 | .268444062 |
| learned task | .279831072 | .298500422 | .271909504 | .267557302 |
| uniform mean | .332852549 | .299392568 | .284566316 | .271059750 |
| uniform median | NA | .299392568 | .293223773 | .286411348 |
| uniform ridge | .279628934 | .281888577 | .286033176 | .324093428 |

At the previously nominated primary three-pass budget, learned task
has 1.94% lower aggregate RMSE vs learned shared, 4.23% vs fixed task,
4.45% vs uniform mean; 0.31% higher than five-pass uniform mean
(40% fewer forward passes, not established latency savings or equivalence).
3/3 folds beat fixed task; 2/3 beat learned shared. Against one-pass
ridge, aggregate RMSE reduces 2.76%, but area normalized RMSE worsens
from .047842283 to .053584707 (~12.0% higher), count improves from
.392550375 to .380786339 (~3.0% lower). Aggregate score is dominated
by count squared error despite normalization. Learned task loses to
conventional selection at two passes. Five-pass task vs shared differs
only in aggregation since both use all transformations. No general
superiority, no inferential claim, no unseen specimen evaluation.

Closest prior work checked via public abstracts: Kim et al., Learning
Loss for Test-Time Augmentation, NeurIPS 2020
https://proceedings.neurips.cc/paper/2020/hash/2ba596643cbbbc20318224181fa46b28-Abstract.html
already learns instance-level transformation loss and selects lower-loss
transforms. Molchanov et al., Greedy Policy Search UAI 2020
https://proceedings.mlr.press/v124/lyzhov20a.html ; Shanmugam et al.,
Better Aggregation in Test-Time Augmentation ICCV 2021
https://openaccess.thecvf.com/content/ICCV2021/html/Shanmugam_Better_Aggregation_in_Test-Time_Augmentation_ICCV_2021_paper.html ;
Tomar et al., Learnable Test-Time Augmentation for Source-Free Medical
Image Segmentation MIDL 2022 https://proceedings.mlr.press/v172/tomar22a.html ;
Adaptive TTA via KL-regularized reinforcement learning 2026
https://www.nature.com/articles/s41598-026-62059-4 already studies
sample-specific sequential transformation selection in classification.
Do not claim novelty for learning losses, selecting transformations,
aggregation, or sequential selection alone. Full-text equivalence
audit and matched adaptations remain outstanding.

Decision: retain current one-shot selector as a FROZEN DEVELOPMENT
REFERENCE and provisional candidate, not accepted primary novelty.
Do not tune another version on the 63 plants simply to improve results.
Seek supervisor decision by 3 December on a scientific-query-aware,
cost-sensitive policy that allows early stopping and accounts for shared
computation across queries, with explicit per-target risk control.
Existing work on multi-task decision-aware compute allocation is also
a required novelty audit; this idea is not established new. The current
selector supports single-target point estimates only, not reliable
scientific verdicts, sequential adaptation, or actual agent efficacy.

Before prospective inference: approve estimands and a predeclared
per-target error/cost criterion; include one-pass calibration, fixed
target and shared learned policies, direct adapted loss-predictor
baseline, uniform and greedy TTA with learned aggregation; compare
at matched forward counts and measured end-to-end latency. Preserve
all targets and budgets; no claim of equivalence without a justified
margin. Use specimen-level independent resampling (genotype blocking
where appropriate), not frames/probe calls as independent units.
Require source/rights audit, checkpoint training-overlap evidence,
separate development and test roles, independent review and supervisor
signoff. No new held-out inference approved here. Candidate 253 groups
remain metadata-screened only.

Provenance screen: PhenoLeaf-TS project page describes 318 separately
recorded plants in controlled chamber; CVPPP challenge site describes
A1-A3 lab sources and A4 from Aberystwyth, suggesting distinct
collection origins but not proving byte or biological independence.
https://pisyntor.github.io/PhenoLeaf-TS/
https://www.plant-phenotyping.org/CVPPP2017-challenge
Public model listing indicates November 2024 checkpoint activity;
exact pinned revision a75bc3d595148ebc62afad7c9800908279e7aea8
could not be retrieved through web in this check. Exact training
manifest and authors' confirmation needed; CVPPP challenge use terms
also require checking before obtaining training images for comparison.
No overlap clearance claimed. Existing independent runtime/fixture
release gates remain unchanged. IJCAI submission remains mandatory;
if novelty gate fails, select supervisor-approved diagnostic/system
contribution rather than present this heuristic as SOTA.
