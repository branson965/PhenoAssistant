# PhenoGuard: proposed primary study decision (2026-11-30)
Internal AI-assisted research planning only; not submission prose, approved
protocol, independent review, or authority to release data. Human authors
must select and verify the contribution, endpoints and analysis before release.

## End of infrastructure expansion
Researcher-reported Job 65539 COMPLETED 0:0, allocated one GPU for 96 s.
ReLeaf synthetic smoke 3/3, scalar selftest passed, receipt SHA256
7b0464d1b9b54d589cc79a323a70f5cdfff150300c6b7cf473c250a29cdd7073.
Blank and noise produced no masks; synthetic ellipses produced one mask.
These are engineering outputs, not biological validation. Configuration
directory warning was nonfatal; use a private writable config directory
for any later approved run. No benchmark crops or labels opened in smoke.
Do not change pinned environments or Phase 7 freeze. No further synthetic
or retrospective search, checkpoint downloads or dataset acquisition
unless needed by a selected, approved scientific experiment.

## Recommended direction: benchmark-first, conditional method claim
Study real tool executions where measurement requests differ but evidence
is held fixed. Distinguish three questions:
1. Admissibility: is the requested quantity identifiable given the supplied
   acquisition, units, specimen identity and measurement semantics?
2. Numerical accuracy: for an admissible quantity, does the actual tool
   prediction fall within independently justified measurement tolerance?
3. Reporting decision: does the agent return a supported, accurate quantity
   (or correctly decline an inadmissible request), without excessive abstention?

This is a proposed empirical distinction from generated memory-state
experiments such as SciValidityBench, not a first-of-kind claim. Existing
downstream-aware QC, selective prediction and scientific tool-agent
benchmarks remain competitors. Earlier acquisition, correction, routing
and structural-validation candidates are not revived as primary novelty.

## Proposed experiment matrix
E1: Fixed observation/evidence, independently authored paired requests:
    admissible visible projected pixel union area or visible instance count
    versus a genuinely unsupported quantity (e.g. physical or total area
    without required information). Include positive controls and
    legitimate ambiguity; do not assume all conversion requests invalid.
    Expert adjudication before prediction access; same evidence within
    pairs; separate semantics-only from actual domain-shift cases.
E2: Real measurements on independently released images. ReLeaf
    CropAndWeedAndLeaf as primary external candidate; Mask2Former and
    potato SAM on relevant approved subgroups, ReLeaf generalist on
    cleared cohorts. Do not assume every species has a qualified specialist
    or treat a field crop as whole-plant truth. Assess all attempted
    predictions against approved references; no threshold optimisation
    on evaluation results. PhenoLeaf-TS longitudinal extension only
    if exact training provenance and reference semantics cleared.
E3: Paired scientific-agent decisions using exactly the same observable
    evidence and permitted actions across conditions. Conventional rule
    baseline plus calibrated task-risk reference, same-information LLM,
    generic Critic, author-selected intervention, descriptive oracle.
    Precompute/pin immutable tool outputs where appropriate; label replay
    as replay, measure live agent behavior separately. No secret gold
    or reference error supplied to any deployable policy.
E4/E5/E6: prespecified source/species and trajectory analyses, component
    ablations and actual cost. Secondary; do not delay E1-E3 for breadth.

## Candidate primary estimand, not yet frozen
For each reviewed request record:
- admissible + correct numerical report: +1;
- admissible + outside-tolerance report or unsupported asserted quantity: -1;
- admissible + abstain/clarify/failure: 0;
- inadmissible + appropriate nonreport/clarification: +1;
- inadmissible + unsupported report: -1;
- inadmissible + system failure: 0.
A qualified report is correct only when its actual claim and units match the
independently permitted answer set; otherwise adjudicate before outcome
scoring. Genuine ambiguous cases require separate permitted-answer gold
and cannot be silently forced into binary labels. Include them in registered
inventory and report separately until an approved primary rule exists.
No outcome-based removal of cases. Average equally within the predeclared
paired request family and specimen/source group; choose source weights in
advance. Compare paired group-level utility of the intervention against
one prespecified conventional rule + task-risk comparator. Also report
valid-request correct-report fraction, unsupported-report fraction,
numerical error, failures, abstentions, coverage, and inference/agent cost
separately. Utility weights are a design suggestion, not scientific truth;
authors may reject them before release. Include fixed-weight sensitivity
and specify how coverage/cost noninferiority is tested. No test-derived
matched-coverage threshold or post hoc baseline selection.

Proposed success gate for method route (requires human choice):
positive lower confidence bound for the primary paired contrast, practical
effect threshold justified in advance, and no unacceptable loss in valid
correct reports or budget. Predefine one primary contrast; other comparisons
secondary with appropriate multiplicity control. Negative/null outcomes
remain reportable; no test-informed redesign. Benchmark-only route requires
demonstrable insight beyond ordinary rules and scientifically credible
independent references, even if intervention fails.

## Units and sample-size constraints
ReLeaf metadata: 345 crops, 308 parent images, 173 subset-session groups.
Neither session independence nor biological independence is established.
Possible calibration/evaluation allocation only after reviewing species,
session and biological identity; group all related crops. No assignment
made. PhenoLeaf-TS: 253 candidate plants, 21 genotypes, two singleton
strata; hypothetical 80/173 allocation, no role assignment. All filenames
predate specialist checkpoint; overlap not cleared. Power/precision must
use paired group differences and dependence structure, not raw request or
frame counts. For planning, if independent group-level paired differences
have SD s and target difference d, approximate two-sided 5%/80% power
requires n=(1.96+0.84)^2*s^2/d^2; sensitivity only, not final sample size.
No sample-size promise before specifying an estimand and design effects.

## Critical release items (currently outstanding)
- Human author selects benchmark-first or distinct independently formulated
  mechanism, and makes an IJCAI go/no-go decision.
- Exact checkpoint/dataset separation evidence for each evaluated model;
  published ReLeaf train/test statement is helpful but exact provenance
  and reference annotation dependence need review.
- Independent reference adjudication, permissible quantities, tolerances,
  unit/calibration requirements and allowed actions; source rights.
- Custodian-held grouped split, image-only and reference-only manifests,
  outcome-blind case inventory, approved endpoint/contrast/utility/weights,
  sample-size justification and separate calibration/evaluation permissions.
- Real agent runtime and billing/rights approval. Existing 108 C3/C4/C8
  qualification runs are not independent scientific evidence and do not
  establish that the proposed new intervention works.
- Frozen scientific policy, evaluator, execution and analysis scripts,
  with no test labels or outcomes accessed before the relevant release.

Recommended sequencing: select design by 3 Dec; complete release by 7 Dec
if feasible; first outcome-bearing study immediately after release.
If no credible contribution or independent study feasible, defer rather
than produce a weak IJCAI submission. Retain 34.50% as last recorded
weighted readiness, not a recalculated percentage or acceptance likelihood.
