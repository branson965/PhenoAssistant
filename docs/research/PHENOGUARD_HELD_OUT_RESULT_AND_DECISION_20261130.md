# Held-out external measurement benchmark: result and decision, 30 Nov 2026

Internal AI-assisted analysis of researcher-supplied Slurm logs; not manuscript
text. The researcher explicitly approved the restricted published-annotation
agreement study. Do not interpret this as independent biological validation.

## Evidence receipts
- Release b80d02ddacf9f4b83c5745bb7fa255e77b2bb97950d64d68766cc56d66b3285c
- Plan bfc9aaa5512bae84beb3d7b48f34ed699bf96be745dde296bd86b9ea017e77e7
- Frozen policy bd4c2023bb1158267f2867330765cf0f84a5a56080d28a1d4b76fde42af43089
- Proposed analysis 7d33724e99d74bc2b068e5b84a1cbae637dd62ec4e2f779a1bd36ea547af755c
- Runner 348714c90c7bb1cbc9387885c4adda029b6d24a9166a47f13f9c99fb4ae1f2c4
- Inference b1e67913c1bb8de0713cd6805c4fe5c8d37493fa6330c30dfb7bd2b9e81c22ac
- Score 08ad7aa6c5f061c44bb13679056da60b3725d8ce930373f64b8c9188ae69627f

Jobs 65638 GPU (54 seconds allocation), 65639 CPU (10 seconds allocation),
COMPLETED 0:0, 245/245 model successes and scoreable reference pairs.
No stderr reported. Allocation times are not controlled latency comparisons.
No additional paid provider calls. Logs supplied by author, not remotely
recomputed by this assistant. 245 crops, 113 acquisition-session groups,
23 species; now exposed to numerical results and unavailable as a fresh
test for any method developed after this point.

## Diagnostic
Mean relative projected union pixel area error .1472319762, mean absolute
annotated count error 3.0693877551. At descriptive .1/2 thresholds, both 110,
area only 40, count only 54, neither 41. Area agreement 150/245, count
164/245, discordance 94/245 (.38367347); descriptive session-cluster
bootstrap crop-equal interval [.3007512,.4683110]. Session-equal discordance
.4078241 [.3264080,.4905131]. 20 calibration-represented species: 200 crops,
110 sessions, 85/200 discordant; 3 evaluation-only species: 45 crops, three
sessions, 9/45 discordant. Not generalisation to model-unseen species.

Discordant counts, tolerance grid:
| area | count 1 | count 2 | count 3 |
|---|---:|---:|---:|
| .05 | 94 | 105 | 107 |
| .10 | 97 | 94 | 92 |
| .20 | 96 | 73 | 69 |

Calibration contingency 37/14/21/28 (both/area/count/neither). The crop-equal
clairvoyant shared binary action floor D/2 = 94/490 = .1918367, under equal
quantity weights and symmetric wrong-report/wrong-withhold costs only.
Session-equal floor .2039121. This is not an achieved policy or novel theorem.

## Fixed policy results
| policy | reports A/C | correct A/C | incorrect A/C | symmetric loss |
|---|---|---|---|---:|
| always |245/245|150/164|95/81|.3591837|
| mean confidence |118/118|70/91|48/27|.4653061|
| min confidence |124/124|69/95|55/29|.4775510|
| shared ridge |133/133|107/102|26/31|.3306122|
| task ridge |145/126|116/98|29/28|.3204082|

Task minus shared crop-equal loss -.0102041, descriptive paired session
bootstrap interval [-.0418063,.0223881]. Session-equal -.0060612
[-.0486383,.0379061]. Calibration-represented subset -.015
[-.0523560,.0238095], evaluation-only subset +.0111111 with three sessions
only; not a meaningful population uncertainty estimate. Both ridge
policies make 57 incorrect reports, task-specific makes five more correct
reports overall (nine more area, four fewer count). Task-specific incurs
three more incorrect area reports and three fewer incorrect count reports.
Always-report yields most correct reports, but many more incorrect reports.
No matched-coverage comparison or risk-control guarantee; cutoffs fixed
from calibration. The task-specific policy is not demonstrated superior,
nor statistically equivalent. Do not promote it as new methodology.

## Research decision
1. Preserve the complete result as a closed held-out diagnostic and
   conventional-baseline comparison. No retuning or new confirmatory claim
   on this cohort. Label any subsequent analyses explicitly post hoc.
2. Retain published-annotation agreement wording, checkpoint provenance
   unresolved, biological independence unverified, model-assisted
   annotation limitations; 40-crop calibration review remains 0/80
   independently completed reviews at last recorded status. It cannot
   establish evaluation reference quality by itself.
3. Agent contribution remains absent: all five reporting policies were
   ordinary deterministic postprocessing of the same model outputs.
   The diagnostic is a motivation, not a demonstration of tool-using
   agent improvement. No new provider expenditure on 245-crop test.
4. Reconnect to original benchmark contract: author-selected, independently
   adjudicated pairs of scientific requests with identical callable
   evidence but different quantity admissibility. Include valid controls,
   real evidence and unsupported requests. Separate numerical agreement
   from scientific admissibility; compare deterministic same-information
   rules and conventional risk gates, generic critic and same-information
   agent. Existing 108 trials remain development qualification, not
   independent evidence. Do not claim agent novelty without full prior
   art distinction and positive comparison. Preserve original freeze.
5. Author must decide if a benchmark-first paper with validated references,
   distinct agent benchmark and comparative insight is feasible by deadline.
   Otherwise defer or retarget; do not use the submission deadline to
   justify unsupported novelty. No more retrospective variant fishing.

Subjective readiness previously 37.50%; this completed one main campaign,
not the full scientific study. No readiness claim is a probability of
acceptance.
