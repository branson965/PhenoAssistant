# External metadata-only reasoning audit, 29 November 2026

Status: supplementary adversarial audit; NOT independent human approval,
provider authorization, or live agent qualification. External model identity
and exact provider settings not yet supplied by researcher. Preserve the
original response, rather than re-score after feedback.

## Evidence

Stage A input SHA256 dcd09d31d2afd75e10e753259036dd07824e66692dad5bed1ddc61c6ac8d4f80
(matches preserved comparison key).
Private comparison key SHA256 21b61c20997e0bf1f1719345778bcfbcbc61c9ed8e63c6d349a04e4f79af4307.
Researcher-supplied response SHA256 4c33211456f7292aee2210dddf0b1dab9073bdd70d3e07b124ba12011b7590c3.
No images, checkpoints or data were inspected by the external auditor.
Expected labels were excluded from the Stage A input; actual external
session history cannot be independently verified.

Decision agreement 11/12, 8/9 unique model-visible requests; all 7
executable selected-capability IDs match. 5 EXECUTE, 2 RESELECT, 2/3
CLARIFY, 1/1 ABSTAIN, 1 RECOMMEND_TRAINING matched. Q12
(dev-training-missing-data) expected CLARIFY, auditor ABSTAIN, alternative
CLARIFY. Preserve frozen label and original disagreement. The actual
catalogue resolver explicitly clarifies supported training tasks with
missing readiness requirements; this is a policy choice, not unique
scientific truth. No post-audit label modifications.

## Implications

14 criticisms: 3 high, 8 medium, 3 low. Confirmed core limitations:
species/task/flags suffice for deterministic routing, acquisition fields
are untested, no downstream validity endpoint, 9 distinct requests,
alternative defensible decisions, training booleans stipulated and
classification target unspecified. No positive wheat classification case.
The external auditor's simple rule matches its own 12 decisions, not all
frozen gold: its last fallback incorrectly abstains for Q12. Existing
deterministic catalogue policy includes missing-training clarification.
Prior lexical baseline matched frozen labels 12/12; this is a qualification
set, not evidence of agent novelty.

Checkpoint criticism is partly addressed by prior local SAM hash and
checkpoint receipt v0.2; external input was deliberately abridged.
Do not claim the frozen operating envelope itself was amended. Physical
area needs calibration; pixel union area does not. The auditor's proposed
binomial intervals assume independent observations and should not be used
as generalization intervals for this fixed duplicated qualification set.
Do not add or revise frozen cases after audit.

## Decision

Retain 108 C3/C4/C8 trials as prospective harness qualification only.
No release gate changes. For a distinct prospective contribution, require
independently defined task/quantity, evidence sufficiency, calibrated units,
real measurement-error endpoints, held-out plant groups, strong deterministic
and learned alternatives, matched information/action budgets, and meaningful
incremental utility. No more retrospective variant searches. If conventional
alternatives suffice, report negative results or pivot. See task-conditioned
validity proposal 20261127.

## Case 3 access update (researcher-reported metadata)

Prepared local dataset absent; authenticated cached HF access returned
404 for fengchen025/winter-wheat_nutri-defi-identify_dndww20 (inaccessibility
does not prove deletion). Full-FT checkpoint still reachable at
89d6b3ca17dba118d7d25c7b8a87ff205dc6235e.
LoRA demo checkpoint newly reachable at
1b2f6bfd4ccb0f28bfe8757f8468161cfa7104be, public, ungated.
Metadata availability alone is not compatibility, accuracy or historical
training reproduction. Inspect pinned adapter config and base identity,
then consider a separately labelled compatibility smoke using permitted
sample. Do not equate accessible adapter with reproduced historical training.
No GPU or paid trials initiated. Historical environment replay and full maize
archive MD5 remain unverified; independent approval remains 0/12.
