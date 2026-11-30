# Parallel calibration study, 30 November 2026
Internal AI-assisted research plan, not manuscript text or approved test release.
The researcher agreed to progress independent tracks in parallel. This is a
proposed development/calibration experiment against published references,
not a declaration of independent human approval or checkpoint independence.

Source split receipt adad71ffaa32a2e92f38d8f54adc7939c33e5d456db6e2511e8ebc5b56cc882f:
100 calibration crops, 60 sessions, 20 species; 245 evaluation crops, 113
sessions, 23 species; 40 calibration crops selected for blinded review.
Zucchini, poppy, common bean have one session each and are evaluation-only.
No biological independence established. Human review remains blinded;
never provide the reviewers with calibration predictions, published labels
or error results before their original annotations are sealed.

Fixed ReLeaf YOLO26m checkpoint/settings previously qualified. Compare
projected union pixel area and annotated visible instance count against
published model-assisted human-corrected polygons. Do not equate annotated
crop target-plant semantics with all detections or biological truth.
Report continuous relative area and absolute count error; tolerance grid
(5%,10%,20%) x (1,2,3 leaves), with 10%/2 for the historical descriptive
risk comparison only. Not a biological tolerance. Preserve failures.
No evaluation image or label member access in this implementation.

## Mathematical diagnostic
For a scoreable specimen with binary correctness V_A,V_C at fixed
tolerances, shared binary reporting decision d has per-request symmetric
classification loss (|d-V_A|+|d-V_C|)/2. The best clairvoyant common
decision has loss 1/2 exactly on discordant cases, 0 otherwise. Hence
minimum shared oracle loss D/2 where D=P(V_A != V_C). Assumes equal
task weights, symmetric wrong-report/wrong-abstain costs, both requests
admissible, same underlying predictions. It is not a bound on arbitrary
utility, accuracy, a learned policy, numerical error or different
verification actions. A simple diagnostic, not a novel theorem.

## Fixed development contrast
One ordinary multi-output ridge estimator (alpha=1, training-only
standardisation, equal session total weights), predicting each binary
error from same six observable model-output features. Shared score is
mean of two outputs; task-specific score is corresponding output.
Five deterministic session-held folds. Fixed mean/min confidence,
random expectation and label-aware descriptive oracle. Rank at fixed
fractions 25/50/75/100% of scoreable crop inventory. Stable ID tie-break.
Report all-attempt correct-report fraction and actual coverage. Curves
are descriptive matched-rank comparisons, not deployable risk guarantees.
Reference failures not assigned fabricated labels. Proposed OOF cutoffs
and full calibration fit recorded but not approved deployment; score
distribution can shift on refit. No model/hyperparameter search.
No species label in policy features. Distinct sessions not necessarily
independent biological observations.

This is a strong conventional comparator, NOT an agent or new method.
No claims of real agent decision improvement from replay.
If task-specific score offers no meaningful benefit, do not pursue
the same method as primary novelty by trying extra variants.
For any new intervention, authors must specify distinct mechanism,
primary contrast and practical benefit before evaluation release.
Selective prediction and active feature acquisition are established:
https://proceedings.mlr.press/v97/geifman19a.html
https://ijcai.org/proceedings/2026/860
https://doi.org/10.1007/s44248-026-00113-2
Full prior-art equivalence review remains outstanding.

## Release and work split
Run only calibration and report as agreement with published annotations.
Before independent evaluation, freeze scientific estimand, reference
meaning, provenance, split/custody, actual policy, analysis, tolerances
if claiming meaningful accuracy, and independent human decision on release.
If human review is delayed, a paper restricted to published-label
agreement can be considered; it cannot claim independent biological
validation. Review quality and agent utility remain separate gates.
No new paid calls. No modification to Phase 7 freeze. No automatic
evaluation job. No manuscript generation.
