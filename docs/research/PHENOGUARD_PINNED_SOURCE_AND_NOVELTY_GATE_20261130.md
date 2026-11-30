# Pinned source and novelty decision audit — 30 November 2026

Internal AI-assisted planning/evidence accounting, not manuscript text or
approved protocol. Researcher reported PHENOGUARD_PINNED_METADATA_AUDIT_PASS=true
on local branch feature/phase8-wednesday-gpu-smokes at f12ef1809fcfeb86f66f0201cdcc14b51d53d759.
Inventory, README and reciprocal manifest hashes verified. Archive size
matched historical source pin; full archive bytes were not rehashed in this
operation. Pinned linked LICENSE.md SHA256
16bc70a60ffe68cb657ef85f2edde966bae510a8c1634b6edced8785a82a43f2
matched historical reviewed manifest. Original La Trobe University terms
permit non-commercial academic research/teaching and academic publications
with mandatory citation; no redistribution/republication/public hosting
of dataset files without prior written permission. Keep private raw data
and masks out of GitHub, supplementary packages and external providers.
Source revision ee4c8dac44593a69c8a72e1ca09d686133161d92, archive SHA256
608c7b07125281fb92517182c0873d1a9c87d696e2adedcb11c002173887de2f.
17,082 raw images, 318 plants, 21 genotypes, 63 development plants,
21 development genotypes, 255 remaining before inspection exclusions,
zero unseen genotypes. No new images or masks opened, GPU/API calls zero.
Training overlap and test approval false.

## Recovered prior exposure accounting
Prior researcher-reported candidate eligibility receipt:
data/_staging/ceva_prospective_eligibility_candidate_v0.1.json
SHA256 1fcba6d87a6363292376288744a1cd90cecc11a3839bb28e472424c029d8f46c.
Prior screen reported 2 additional inspection-exposed groups, 253 candidates,
zero size/CRC duplicate-suspect groups. Recover exact inspection groups
from the source inventory and the original inspect() code (sorted label keys,
first three and middle three); union with all selected development groups.
Verify old receipt hash, preserve private exact group IDs in a new local
receipt and obtain custodian review. Metadata equality is not proof of
pixel, biological or checkpoint-training independence. No test split assigned.
Additional unrecorded exposures require exclusion before any final split.

## Additional novelty counterexamples
Naula et al. (2014), Multi-label learning under feature extraction budgets,
explicitly counts the union of features used by multiple predictors; one
extraction can serve several labels. Fixed global subset rather than
instance-specific scientific query policy; nevertheless directly defeats
novelty of shared extraction cost itself.
https://doi.org/10.1016/j.patrec.2013.12.009
Klonecki et al. (2023), Cost-constrained feature selection in multilabel
classification, joint label-vector relevance under fixed cost budgets;
static feature selection rather than per-instance policy.
https://doi.org/10.1016/j.patcog.2023.109605
Wickramasinghe and Zois (2026), Learning What to Solve, selectively solves
dependent binary classification tasks with sequential feature acquisition.
Different target semantics, but substantial additional overlap with adaptive
multi-task allocation. Abstract-level review, full text outstanding.
https://doi.org/10.1109/TAI.2026.3712713
IJCAI 2026 AFA survey section 2 and taxonomy establish generic costly
observations, stopping and prediction with partial observability.
https://ijcai.org/proceedings/2026/860
These are counterexamples to broad priority claims, not proof that all
possible scientific methods are equivalent. Full-text equivalence audit
not closed. Do not claim novelty from shared cost, per-target aggregation,
risk control or adaptive acquisition alone.

Recommendation for human decision by 3 Dec: do not elevate the existing
selector to a novel primary method. Preserve as reference. Prefer a
scientific validity diagnostic/benchmark contribution unless authors can
independently articulate a distinct falsifiable mechanism and defend it
against these prior methods. Evaluate strongest conventional shared-subset
separate-aggregation and one-pass-area/count-specific baselines only under
an explicitly approved protocol, not another retrospective tuning sweep.
No new experiments or paid calls authorized. Existing Phase 7 and 108
qualification trial gates unchanged. Source metadata verification closed;
exact exposure receipt review, model training manifest, tolerances,
custodian and supervisor approval still open. No paper-readiness uplift
claimed solely from metadata and prior-work screening.
