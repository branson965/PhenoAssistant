# PhenoGuard scientific pivot and prospective study candidate — 30 Nov 2026
Internal AI-assisted research planning, not manuscript prose, independent
review, approved protocol or a release authorization.

## Fixed-model falsification
Researcher-reported Slurm 65595 (95 s GPU allocation) and 65596 (6 s CPU)
both COMPLETED 0:0; no stderr, 189/189 generalist and historical specialist
outputs available. Receipts:
- plan 1f104856ab0944c78529d05a861cdb505cd2eac3fe0fb3b1e0372335c7f9a828
- inference 4038fb30104927aa8dd97d4db2e5434b4f052326bbc701dd356140287f370515
- score 75ee2f99c43ae20bf656f0cfdd3107bef93523b6ee81259a92906e8080b43c38
- script d59a0a121260fafbc8f0ba2832ee8ef3275f8cc941bc36424a9173b272c6942b
63 previously exposed plants, 21 genotypes, three frames each. No candidate
access or commercial provider calls reported.

| Outcome | Specialist | ReLeaf |
|---|---:|---:|
| Mean relative projected pixel area error | .0509924 | .3486663 |
| Mean absolute visible instance count error | .783069 | 4.010582 |
| Area within exploratory 10% | 160/189 | 85/189 |
| Count within exploratory 2 | 185/189 | 66/189 |
| Exactly one quantity within tolerance | 33/189 | 67/189 |
| Reported frames | 189/189 | 189/189 |

Generalist minus specialist all-attempt correct-report fractions:
area -0.3968254, count -0.6296296. Descriptive whole-genotype bootstrap
95% intervals respectively [-.4603175,-.3333333], [-.7089947,-.5449735].
Generalist relative area error by early/middle/late sequence quantile
.7479667/.2329460/.0650863, specialist .0906613/.0390368/.0232791.
Model winners by continuous error differ between quantities on 36/189
frames (2/9/25 across bins). Specialist wins area on 156/189, count
on 159/189 (18 count ties). No generality, biological growth-stage or
latency claim. Relative error denominator and acquisition changes may
partly explain temporal pattern. Training independence unresolved.
Even a clairvoyant alternative model selector can improve specialist
correct-count fraction by at most 4/189 (2.12 pp), area by at most
29/189 (15.34 pp); these are loose mathematical bounds from remaining
errors, NOT observed gains or prospective power estimates.

Decision recommendation: retire model selection as the primary novelty,
keep specialist fixed for Arabidopsis. No further exposed-cohort policy
search. Generalist remains a reference for its published external field
benchmark. These results add a fixed conventional comparator, not
evidence for the agent intervention.

## Proposed primary contribution: empirical measurement reliability benchmark
Recommend benchmark-first, not a new agent method on present evidence.
Scientific question: when a callable, successful segmentation output is
used to answer different admissible scientific measurement requests, how
often does correctness differ by requested quantity, and how much does
standard task-conditioned quality control resolve? Separate numerical
accuracy from unsupported measurement semantics. Do not claim novelty for
selective prediction, measurement-specific error, abstention, or ordinary
quality-control rules. Benchmark acceptance conditional on independent
labels, adequate breadth, actionable comparative insight and a defensible
literature distinction. No submission if none clears the bar.

New closest works checked at abstract/search level:
- SCI-AGENT-EXAM https://arxiv.org/abs/2610.32441: expert-curated scientific
  workflows; workflow realism and structured numerical checking not novel.
- SciResearch-Eval https://arxiv.org/abs/2611.21541: scientific judgment in
  interactive measurement/simulator tasks; scientific measurement validity
  itself is not a defensible broad novelty claim.
- SciRIGOR https://arxiv.org/abs/2609.06192: evidence-grounded scientific
  analysis with claim-support paths; auditability and artifact fidelity
  not sufficient novelty alone. Full paper equivalence reviews required.
Existing SciValidityBench and ReLeaf prior art remain relevant.
These are screening results, not exhaustive literature clearance.

## Minimum viable independent study proposal (human authors must approve)
Use CropAndWeedAndLeaf as primary external field source if eligible.
Published dataset 345 crops (15 per 23 selected species), 308 parent
images, 173 subset-session groups in pinned archive inventory. Paper
section 3.3 documents preliminary-model preannotations and human CVAT
correction. Section 5 reports exclusion from ReLeaf training. The
published selection also excludes some species and small plants;
not representative of all field conditions. Official text:
https://openaccess.thecvf.com/content/CVPR2026W/V4A/papers/Martinko_ReLeaf_Benchmarking_Leaf_Segmentation_across_Domains_and_Species_CVPRW_2026_paper.pdf
No candidate archive members opened by preparation. Confirm exact release
checkpoint training separation and annotation-model relationship with
authors; note residual general pretraining uncertainty. Do not claim
independent ground truth from published model-assisted labels alone.

Provisional grouped design: 60 subset-session groups for calibration,
remaining 113 for evaluation, subject to checking cross-session biological
identity and source metadata. If same physical plants span sessions,
merge groups before planning. Keep all crops of each parent image and
session together; custodian chooses split before outcomes and holds
references. No roles assigned. Species support and count balance must
be independently verified; report realised counts and coverage, not
assume 23 species represented in both partitions. Do not tune allocation
after outcomes. PhenoLeaf-TS remains optional separate replication only
if training overlap cleared; alternative from-scratch development-only
training would be a different model arm, not proof of independence of
the current specialist.

Reference qualification: custodian and independent reviewers select an
outcome-blind reference audit subset before predictions are available,
sample by session with coverage of species and acquisition variation.
Initial target 46 crops (2/species if feasible); not power calculation
or sufficient by fiat. Independently inspect raw crop before showing
published annotation, record visible target-plant attribution, truncation,
occlusion, leaf boundaries/count, uncertainty and annotation completeness.
Review all flagged cases and define reference eligibility before model
outputs; retain ambiguity and exclusions with reasons. If substantive
disagreement remains, independently reannotate the primary evaluation
set or restrict claims to agreement with published annotations.
Define tolerance by scientific use, not by the historical 10%/2 values.
Mask union in crop pixel units and visible annotated instance count,
not total plant leaf count, physical area or dry mass. Reference errors
and agent interpretation errors must remain separate.

Proposed primary descriptive endpoint: proportion of successful
eligible outputs for which exactly one of the two requested quantities
meets the independently approved tolerance. Report all-attempt correct
report fractions and failure rates too. Pair by crop, aggregate within
predeclared source groups, estimate uncertainty by group-level
resampling (descriptive unless independence/sampling supported).
Primary estimand and source/plant/group weights require author approval.
Do not interpret this endpoint as evidence of agent improvement.

Secondary prospective comparison: conventional fixed ReLeaf output,
mean/min score gate, calibrated task-specific risk reference, identical-
information agent and generic critic, and a specific author-selected
intervention only if distinct. Define operating point from calibration
only; report valid correct-report coverage, unsupported reports, risk,
and actual cost. All policies receive same evidence, action budget and
metadata. No hidden labels, no post-hoc selection or matched-coverage
thresholds on test. Report joint outcomes; abstentions/failures in
denominators. A single primary agent contrast must be frozen separately
if the method route is selected. Existing 108 trials remain qualification
only and separately gated. Do not count repeated requests as specimens.

Precision planning: for bounded [0,1] independent, equally weighted
session summaries, approximate worst-case normal half-width 1.96/(2
sqrt(113)) ≈ .092; not a guarantee, not a paired power calculation, not
valid for unknown cross-session dependence. The actual design must
justify its inference target, weights, variance and cluster independence.
Small group counts and unequal session sizes can limit precision.
No sample-size claim based on 345 crops or multiple task requests.

## Release decision
Before any prospective outcomes: human author selects question, estimand,
practical threshold and comparator; independently reviewed reference
semantics/rights and checkpoint provenance; independent custodian
approves exact groups and image/reference manifests; calibration policy
and analysis frozen before evaluation release. No approval synthesized
by this note. The qualified identity runner is PhenoLeaf-specific and
does not yet constitute a prospective ReLeaf runner. Adapt only once
the protocol and permissions settle. No more engineering-only or
retrospective expansion without specific design need.

Retain last recorded 34.50% readiness as historical subjective planning
estimate, not recalculated percentage or acceptance probability. Stop
claiming new scientific progress solely from completed engineering tasks.
