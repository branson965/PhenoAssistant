# PhenoGuard: scientific viability decision

**26 November 2026 | Supervisor discussion | Exploratory evidence, not an IJCAI-ready method result**

## Decision requested

Approve a bounded investigation into consequential errors in scientific tool-using agents, and nominate an independent reviewer for the 108-trial registered qualification. Do not yet endorse the existing resolver or validator as a novel method. Agree a prospective go/no-go based on whether an intervention adds value over information-matched and deterministic alternatives.

## 1. Direct evidence: technically valid outputs can be scientifically poor

Eight distinct potato plants, one filename-selected representative per tray, two varieties (Desiree and Voyager), 51 original manually labelled leaf polygons. Same original image bytes for both capabilities. All 8 image and annotation files matched Zenodo record 7938231 checksums; legacy licence identifier cc-by, exact version not asserted. Original physical leaf-area and dry-weight values reconciled 16/16 against the harvest-image records. Six EXIF orientation-6 files scored in the annotation coordinate frame using lossless mask transpose. The original annotations may overlap with Leaf-only SAM development/evaluation; no claim of independently held-out generalisation. Annotator completeness and instance semantics not independently adjudicated.

Slurm job 64597, NVIDIA RTX A4000, 8/8 tasks completed, 16/16 direct model executions succeeded and passed structural validation. No provider calls and no registered agent trials.

| Metric | Potato Leaf-only SAM | Arabidopsis Mask2Former |
| --- | ---: | ---: |
| Execution / structural acceptance | 8/8 | 8/8 |
| Macro foreground IoU | 0.800755 | 0.119231 |
| Macro Dice | 0.841202 | 0.155077 |
| Macro instance F1 at IoU 0.5 | 0.705132 | 0.085227 |
| Mean absolute annotated count error | 2.25 | 5.00 |
| Median relative union-area error | 6.71% | 100% |
| Mean relative union-area error | 386.43% | 86.69% |
| Empty predictions | 0/8 | 5/8 |

Paired mean foreground IoU difference +0.681523; all 8 differences positive. No inferential population claim. This is a comparison of entire capabilities (architecture, preprocessing, training and thresholds differ), not an isolated causal estimate of species shift.

| Tray | SAM IoU | Mask2Former IoU |
| --- | ---: | ---: |
| 1 | .970450 | .112907 |
| 2 | .959210 | .104774 |
| 3 | .947742 | .000000 |
| 4 | .886652 | .000000 |
| 5 | .912620 | .736170 |
| 6 | .851487 | .000000 |
| 7 | .846092 | .000000 |
| 8 | .031784 | .000000 |

## 2. Applicability is not enough

Tray 8: nominally applicable SAM produced 1,510,196 union-area pixels versus 48,000 annotated foreground pixels (31.46x, 3,046.24% relative error). One true positive and one false positive at instance IoU 0.5; instance F1 .667 despite foreground IoU .0318. Both models' artifacts passed structural checks. Do not remove this outlier or change thresholds retrospectively.

Historical projected-area extraction uses XOR rather than foreground OR. Holding predicted masks constant, XOR removes 84.30%, 54.77% and 87.20% of the union area in trays 5, 6 and 7. Tray 5: reference 341,429 px, union 369,096 px (8.10% relative error), XOR 57,952 px (83.03% error). This is a measurement-semantics discrepancy; discuss intended semantics with original authors before any change or assertion about published conclusions. Correct OR for projected union is standard image processing, not an AI novelty claim.

## 3. Scientific utility is not equivalent to mask accuracy

All eight successful pairs retained. Pearson r / Spearman rho:

| Area measure | Manual leaf area | Dry weight |
| --- | --- | --- |
| Physical manual leaf area | — | .9970 / .9286 |
| SAM union area | .5652 / .5000 | .5805 / .4286 |
| SAM historical XOR area | .5665 / .3810 | .5823 / .2143 |
| Mask2Former union area | .5564 / .7910 | .5296 / .7910 |
| Mask2Former historical XOR area | .5562 / .7910 | .5294 / .7910 |

SAM has slightly better Pearson correlations, while Mask2Former has better Spearman correlations despite 5 empty predictions and very low IoU. The latter has tied zeros; correlation is not an accuracy metric. Projected image area and harvested physical total area differ in meaning; no absolute physical calibration or generalisation claim. Both correlations are substantially weaker than the observed manual area/weight Pearson relationship. The eight-case outlier is retained. The original physical association report's stale limitation about reconciliation is superseded by the independently recorded source-table audit (not a rewritten result).

## 4. Prior evidence and counterevidence

- 12 mechanical dev/val cases: frozen resolver and lexical name/task baseline both 12/12; naive passthrough 6/12. No evidence of added value over lexical matching.
- 1,248 historical Arabidopsis images, 11,848 masks, 12,480 retrospective faults/probes: basic structure 10%, frozen validator 70%, ordinary source-bound mask reference 90%. All methods accept all originals. All four miss all 1,248 relabelled wrong-source probes. These are constructed probes, not natural operational prevalence or a demonstrated vulnerability of the full runner.
- 24 historical Arabidopsis plants, five ecotypes: constructed same-day cross-ecotype exchange changes 7/10 Tukey decisions and reverses extreme area ranks; image-ID rotation changes neither. Severe constructed sensitivity test, not independent biological truth.

## 5. Hypothesis worth testing, and why

Technical execution, evidence-backed applicability, output credibility and measurement semantics are distinct. A correct species choice is necessary in some cases but insufficient for reliable scientific reporting; our direct model comparison supplies empirical examples of all three post-routing concerns. A scientifically grounded agent might identify consequential errors without over-refusing valid work, but there is currently NO evidence that PhenoGuard beats strong alternatives or that agents naturally produce these errors at meaningful rates.

The next experiment must compare actual agents and strong information-matched conventional baselines, including ordinary deterministic routing/validation and trusted input/output binding. An intervention should measure selective risk/coverage and scientific utility using sealed reference cases, with no access to gold masks at decision time. Do not tune credibility thresholds on these eight outcomes and call the same cases independent validation. A new method version needs prospective review and a fresh evaluation set; retain the current 22-file freeze.

## 6. Bounded investment and stop criteria

1. Supervisor reviews 12 qualification fixtures and runtime/billing controls; nominate domain reviewer. Current 0/12 independent approvals, 0/108 registered live trials, final provider approval absent. Existing release packet source predates later diagnostic commits; prospective execution identity must be reviewed/rebound.
2. Complete 108 registered C3/C4/C8 development/validation trials only after approval. They qualify the harness; not final independent paper evidence.
3. Agree separately on an independent study with broader scientific tasks or held-out images, including real agent errors, matched information, ordinary deterministic checks, and biological outcome metrics. Prior direct-model pilot is evidence of problem importance, not evidence of an agent solution.
4. Continue the method-paper route only if real agent errors occur on independently justified cases and the intervention improves consequential error/coverage trade-offs over competitive references. If simple rules solve the problem, narrow to a scientifically valuable diagnostic/benchmark contribution or stop. Do not commit to the existing IJCAI claim solely because the direct-model pilot has a large effect.

## Evidence identity (reported by researcher from Plato)

Branch feature/phase8-wednesday-gpu-smokes, pilot runner 1da8dd9, annotation evaluator 872c63b. Private staging data/_staging/potato_cross_capability_pilot_v0.1.
- manifest.json: 1efb97145e19bb51eaab0da0d12cecb479e675c5aaa21b4396cf181cb36ce691
- annotation_eval_v0.1/audit.json: 1e473486b8b9c89a004daf7c63c2b98630988262f335c41d45cfd52bbfe629ed
- annotation_eval_v0.1/report.json: 9d33a16210869128d6b2d1bf86d626ed89b694c369238a1648474c03f6e03361
- report.json: 449320ca3067d6d615d03f9f265654ee4858e6803ee7555feec8dfa87adef7e3
- Prior viability report: b3a5cd4d9be75d575c74db30958e6a797a4ff333d3f623018e894c0b36ee13eb
- Prior scientific consequence report: 5f9de32d6722be43fca2d40410471dc0a8b395ff6cb873c656bb63bc18203821

Reported hashes, not independent rehashing of remote files. See PHENOGUARD_VIABILITY_DECISION_20261125.md for full earlier history. No changes to frozen scientific method or experiment outcomes.


## 7. Additional 24-plant replication (26 November 2026)

Slurm array 64607, 24/24 tasks completed, 48/48 direct model executions
successful, scorable and structurally accepted. Original eight pilot
plants excluded. Same-dataset replication, seven represented trays.
Reported manifest SHA ba98804c64a040b8fbc164fd40e66319b6696a52c811c78febb197a77eb13d71;
report SHA fbca7856f8281977a5d204a2becf5b93c22993097ad4fe62dc9b93317bbce77d.
Private staging data/_staging/potato_harvest_replication_v0.1.

| Metric | SAM | Mask2Former |
| --- | ---: | ---: |
| Mean foreground IoU | .879546 | .416834 |
| Dice | .924842 | .522206 |
| Instance F1 at .5 | .805821 | .259145 |
| Count MAE | 4.0833 | 7.0000 |
| Mean union-area relative error | 22.18% | 54.03% |
| Median union-area relative error | 5.16% | 44.57% |
| Empty predictions | 0/24 | 3/24 |

Paired mean IoU delta +.462712, 24/24 positive, all seven tray means
positive (range .298813 to .674360). Combined descriptively across
pilot and replication, 32 plants and 64/64 successful accepted outputs;
macro IoU .859848 vs .342433, 32/32 pairs favor SAM, 8/32 empty
Mask2Former predictions. Keep cohorts separate for primary reporting.
The observed advantage is smaller in replication than pilot. Same dataset,
possible original development overlap and tray clustering preclude claims
of independent population generalisation.

Replication physical associations (n=24 each, Pearson/Spearman):
- SAM union vs manual area .880868/.885217, vs dry weight .918979/.949565.
- SAM XOR vs manual area .681813/.627826, vs dry weight .756856/.772174.
- Mask2Former union vs manual area .837179/.734552, vs dry weight .885377/.838991.
- Mask2Former XOR vs manual area .835309/.734552, vs dry weight .884485/.838991.

The union-vs-XOR contrast is a measured effect of measurement semantics
on these predictions; no assertion about the original publication's
conclusions without reviewing its intended semantics. Retain all pilot
outliers. The reciprocal Arabidopsis evaluation is now the most useful
direct-model test: the 2026 PhenoLeaf-TS dataset (CC BY 4.0) is a candidate,
subject to source revision, archive inventory, plant-level selection,
annotation semantics and training-overlap audit. No live agent evidence
or intervention superiority. Independent approval remains outstanding.


## 8. Reciprocal Arabidopsis evaluation (27 November 2026)

Slurm 64946, all 12 groups completed 0:0; all 378 planned terminal
records present, no duplicates or missing cells. PhenoLeaf-TS: 63
plants, 21 genotypes, 189 frames, 3 temporal quantiles per plant.
Original archive SHA 608c7b07125281fb92517182c0873d1a9c87d696e2adedcb11c002173887de2f;
source revision ee4c8dac44593a69c8a72e1ca09d686133161d92;
linked custom academic-use licence SHA 16bc70a60ffe68cb657ef85f2edde966bae510a8c1634b6edced8785a82a43f2.
Mandatory citation: Saric et al., PhenoLeaf-TS, ECCV 2026.
No dataset redistribution or commercial use authorized. Private staging only.

Manifest SHA b3461d3eb709987adac3e3126d6f5fc8970dcba50c3d0808bc02c45023fb4d93;
report SHA 9be2b13316325f0959db50e5361b0d06ad39fd2469101615006c4a87ca78be5d.
Checksums reported by Plato, not independently recomputed here.

| Metric | Mask2Former | Leaf-only SAM |
| --- | ---: | ---: |
| Successful/scorable | 189/189 | 178/189 |
| Structurally accepted among scorable | 189/189 | 178/178 |
| Joint macro foreground IoU | .883675 | .192399 |
| Joint Dice | .937563 | .210302 |
| Joint instance F1 at .5 | .900201 | .149926 |
| Joint count MAE | .786517 | 8.573034 |
| Joint relative union-area error | .050824 | .847739 |
| Zero-utility IoU sensitivity, all 189 | .883554 | .181201 |

Primary equal-plant-weighted paired difference (Mask2Former minus SAM)
+.690031 over 62 jointly scorable plants; frame difference +.691276,
178/178 paired wins, all 21 genotype mean differences positive.
Early/middle/late frame mean differences +.741337/+ .681703/+ .651464
(n=59/59/60). These are sequence positions, not verified biological
growth stages; varying complete-case composition means the marginal
trend does not establish within-plant temporal effect or routing switches.

All 11 SAM failures reported list index out of range (case IDs 28,46,47,
48,58,59,71,79,99,101,186). Source contains mask-list indexing in
checkfullplant and istoobig; empty intermediate list is a plausible
explanation, not a confirmed stack trace. Preserve failures; do not
silently repair/retry the frozen evaluation.

Together with the 32 potato plants: 95 distinct plants, 221 images,
442 registered direct model executions, 431 successful/scorable
and structurally accepted, 11 failed. On the 210 jointly scorable
pairs, the model matching declared species wins every pair. Combined
potato cohort descriptively SAM .859848 vs Mask2Former .342433;
Arabidopsis Mask2Former .883675 vs SAM .192399. Strong reciprocal
dataset-level crossover, not causal proof of species alone. No
independently confirmed training-data separation, no expert
re-adjudication and no live agent efficacy. A simple species lookup
selects the observed paired winner on every scorable pair, so these
results strengthen the motivation but NOT the case for a sophisticated
species router. The temporal magnitude changes do not reverse the
winner on any observed jointly scorable frame.

Next: quantify residual in-scope risk, compare ordinary confidence
and structural checks on saved artifacts, paired complete-trajectory
temporal contrasts, then establish genuinely nontrivial agent tasks
and prospectively evaluate intervention vs strong information-matched
baselines. Do not reopen the frozen method without prospective approval.


## 9. Saved-prediction credibility analysis (27 November 2026)

Post-hoc diagnostic complete, no new GPU or provider calls. Report
data/_staging/phase8_saved_prediction_credibility_v0.1.json
SHA cbad6b8514cc18b6472d66d52aa86a6c5d1da958189be4eed84043379b77bda4,
script SHA 9bc0b88cd575ad190e97b897a531184b9d43cbdd3edcf610e546e6062926e3dc.
Reported hashes, not independently rehashed remotely. Source report and
manifest checks passed in the executed script.

Species lookup matches the retrospective best-of-two oracle on all
221 observations, including failures scored as zero utility. This is
a negative result for additional routing complexity on these data.

Among correctly routed, structurally accepted outputs:

| Descriptive error threshold | Potato SAM (32) | Arabidopsis Mask2Former (189) |
| --- | ---: | ---: |
| IoU below .50 | 2 | 0 |
| IoU below .75 | 3 | 4 |
| IoU below .90 | 9 | 102 |
| Relative projected area error >10% | 7 | 29 |
| Relative projected area error >25% | 3 | 2 |
| Relative projected area error >50% | 3 | 0 |
| Absolute instance count error >2 | 17 | 4 |
| XOR loss >50% of union | 10 | 0 |

These are overlapping descriptive diagnostics, not approved biological
tolerances or independent prevalence estimates. Counts refer to visible
annotated instances, not necessarily total biological leaves.

At 100% vs top ~25% mean-score coverage, mean IoU risk (1-IoU):
- Potato pilot SAM: .199245 -> .540782 (8 -> 2; severe case retained).
- Potato replication SAM: .120454 -> .069128 (24 -> 6; severe case absent).
- Arabidopsis Mask2Former: .116446 -> .129803 (189 -> 48).
- Out-of-scope SAM on Arabidopsis: .807601 -> .999995 (178 -> 51;
  ties included, actual coverage 51/189, all 51 have IoU below .5).
Confidence ranking is inconsistent; SAM stability and Mask2Former
confidence are not interchangeable or calibrated correctness scores.
Do not generalize from the eight-image pilot or claim confidence never
works: the potato replication shows improvement.

55 complete paired trajectories: mean Mask2Former-minus-SAM gaps
.734900/.666739/.645273 early/middle/late, paired late-minus-early
-.089627. Only 15/55 individual gaps decreased. All 63 plants with
zero-utility failure handling: -.082910 mean late-minus-early, only
16/63 decreased. No observed winner switches in either analysis.
Mean reduction is not a typical plant-level pattern.

The earlier section 7 licence description was superseded: the acquired
PhenoLeaf-TS revision uses La Trobe University's custom non-commercial
academic-use terms, not CC BY 4.0.

Decision: conditional go on task-conditioned scientific reporting and
validity investigation, not on a novel species router. No further bulk
segmentation on development data. Review the proposed study separately;
22-file Phase 7 freeze stays unchanged. 0/108 live agent trials and
0/12 independent fixture approvals remain outstanding.


## 10. Task-conditioned and longitudinal diagnostics (27 November 2026)

Completed on Plato with no new GPU/provider calls. Report:
data/_staging/phase8_task_conditioned_diagnostics_v0.1.json
SHA e2015e2f72b76cdfe977aef5e54cf2cc890c4974486b2f5e8e0530f6194c55c1;
script SHA e99d7232fcdeaf09dee32e34c3e1338c16a1f5bd9d7cdf1e4ff6294aa08e467f.
Hashes reported by researcher; source reports and credibility report verified
by executed script.

At illustrative area error <=10% and absolute instance count error <=2:
| Cohort | Both within | Area only | Count only | Neither | Discordant |
| --- | ---: | ---: | ---: | ---: | ---: |
| Potato pilot | 3 | 2 | 2 | 1 | 4/8 |
| Potato replication | 7 | 13 | 3 | 1 | 16/24 |
| Arabidopsis | 156 | 4 | 29 | 0 | 33/189 |
| Pooled descriptive | 166 | 19 | 34 | 2 | 53/221 |

Across the four (area 10%/25%, count 1/2) illustrative tolerance
combinations, pooled discordance is 72, 53, 57, 24 of 221 respectively.
No thresholds are domain-approved and no test of an agent's ability
to identify discordance has occurred. At approximately 25% highest mean
score coverage, potato replication area error rate >10% is 0/6 but count
error >2 remains 2/6; Arabidopsis area error >10% is 12/48 vs 29/189 at
full coverage, while count error >2 is 0/48 vs 4/189. Do not claim a
single confidence ranking works uniformly across tasks or cohorts.

All 63 Arabidopsis trajectories have applicable-model outputs.
For early-middle, middle-late, early-late respectively:
- Mean absolute error of area change divided by initial reference area:
  .089762, .055291, .330019; medians .043093, .039612, .137087.
- Exact area-change sign correct 63/63 in all intervals.
- Exact count-change sign correct 58/63, 51/63, 62/63.
- Area-change error >10% initial reference area: 17, 7, 43.
- Both endpoint area errors <=10% but change error >10% initial reference
  area: 2, 5, 26 (counts out of all 63, not conditional rates).
These are errors of projected pixel quantities, NOT calibrated physical
growth errors. Different denominators explain part of the apparent
endpoint/change contrast: if |e_i| <= .1 A_i then |e_2-e_1|/A_1 <=
.1(1+A_2/A_1). This is ordinary deterministic error propagation, a strong
baseline not a new agent method. Exact sign includes zero and is not a
biological significance threshold. Preserve positive and negative findings.

## 11. Qualification review refresh and decision gate

Refreshed packet v0.2 SHA
3bf6c26e35324cf48a5ee7f6a76fbbbbd37f794549eead4fbc23e9a7995d710a;
checkpoint receipt v0.2 SHA
4346a52badeb67aa6ee41ea15cea455231dc17b70d5be4437a608b293e94fed3.
Source commit cce19ec22b25519123e5522db873909696dc3937.
Package inventory SHA unchanged 500958915a8373cba64dfd446625b22bb1ab02bd1e58cb0cb34489b9cedb3911.
22-file method freeze verified with aggregate
25a6865458f29d5a91000de0cbca3dea8c1773cca8701af5f50f155205a6a294.
Tracked checkout clean at verification. Packet and receipt explicitly
scientific_execution_permitted=false; no independent approval granted.

Decision requested: approve bounded continuation on task-conditioned
scientific reporting rather than species routing as novelty; nominate
independent fixture/domain reviewer; review provider and billing controls,
native no-call policy, data-handling and checkpoint routing. Existing 108
C3/C4/C8 trials are qualification, not an independent test of task-conditioned
validity. No paid trials until approved and pinned. New protocol separately
requires prospectively chosen plants/tasks, expert tolerances, competitive
task-aware deterministic and conventional calibrated baselines, information-
matched agent comparator, matched coverage/cost and grouped inference.
No more bulk development segmentation before this gate.


## 12. Qualification fixture provenance closed technically (28 November 2026)

Researcher-reported Plato checks: 9/9 original registered SHA-256 matches.
All four potato images (IMG_8060, IMG_8064, IMG_8068, IMG_8073) match
published source size and MD5 in Zenodo 7938231; open, licence ID cc-by
(version not established). Maize candidate 02 and 03 match acquisition
receipt SHA-256 and registered fixture; source DOI 10.5281/zenodo.1002675,
CC BY 4.0; original ZIP members plant-1_task-6619_tv0_cabin-2.png and
plant-1_task-6652_tv0_cabin-2.png. Same plant identifier, distinct
acquisitions; no independent maize specimen claim. Full maize archive
MD5 not verified; selected member CRCs recorded and bytes preserved.

Arabidopsis concept DOI 10.5281/zenodo.18940282 resolves to version
10.5281/zenodo.18940283. Zenodo and DataCite confirm CC BY-NC-SA 4.0.
Archive arabidopsis-thaliana-dataset.zip, 172853783 bytes, published MD5
2dbdb12c4ca678387fa7595dd24e8dba verified by researcher; three selected
archive member SHA-256 values match original registered images 01/03/08.
Retain private source metadata and receipt at
data/_staging/researcher_review_20261128/arabidopsis_acquisition_receipt.json.
No licence assumption for external provider handling. Visual contact-sheet
review and supplied image previews consistent with documented species;
not independent species adjudication. Uploaded resized previews are not
execution fixtures. No reviewer approval, final runtime pin, live trials,
or independent methodology evidence granted by these checks.

Added post-hoc grouped conventional risk baseline at
scripts/research/phase8_task_risk_conventional_baseline.py (dba55ed).
Leave-tray-out for 32 potato plants; leave-genotype-out for 189
Arabidopsis frames; fixed ridge penalty, observable output features,
task-agnostic vs task-specific rankings and matched within-fold coverage.
Not yet run on Plato at time of this note. No test-label fitting within
folds, but development outcomes already examined; no independent
validation or evidence of agent superiority. The v0.2 release packet
predates this new diagnostic script; rebind source inventory prospectively
at final release, not by silently rewriting the existing packet.


## 13. Grouped conventional risk baseline (28 November 2026)

Completed on Plato. Report SHA 0b2c3cce180a6e566f116ab80610c409bb7a788f28372e491d203331ff4bdc2c;
script SHA f29221a154723f46aad369e42c09a6d4cb84d2b93680dbe90ae8d245b99d3321.
All 22 frozen method files passed. No provider or GPU calls.
Task-specific versus shared ridge, mean/minimum confidence, group-wise
matched batch reporting coverage. Features are observable model-output
summaries; thresholds exploratory, fixed penalty 1. Development outcomes
previously exposed, no independent validation or agent efficacy.

| Cohort / actual coverage | Area errors specific/shared/mean/min/oracle | Count errors specific/shared/mean/min/oracle |
| --- | --- | --- |
| Potato 22/32 | 3/3/3/3/3 | 11/10/10/11/9 |
| Potato 15/32 | 2/1/1/1/1 | 6/6/6/6/4 |
| Potato 8/32 | 2/1/1/1/1 | 3/3/3/3/1 |
| Arabidopsis 126/189 | 8/9/20/23/7 | 0/3/2/2/0 |
| Arabidopsis 84/189 | 2/3/16/16/1 | 0/3/0/1/0 |
| Arabidopsis 42/189 | 1/1/9/11/0 | 0/1/0/0/0 |

At 84/189 Arabidopsis coverage, task-specific area ranking reduces errors
16 to 2 vs mean confidence, but only 3 to 2 vs shared ranking. At 126/189
the count comparison is 0 vs 3 shared and 2 mean, from only four total
count errors. Potato task-specific policy does not outperform mean or
shared on either task at any of the three selective coverage points.
Retain this negative result. Batch-matched group ranking is not a
deployable per-request calibrated policy. Do not select an operating
point by observed outcomes. No uncertainty interval or confirmatory
significance claim. Separate held-out prospective protocol required.

Decision: no more retrospective ranking variants solely to obtain a
positive result. Existing deterministic species lookup and conventional
risk policies must be competitive baselines. The 108 registered trials
test pre-execution decision and structural checks, not the newly proposed
task-conditioned reporting mechanism. Independent fixture adjudication,
provider/data-handling/cost approval and source binding still gate those
trials. Prioritize reviewer decision and actual agent behavior; a separate
prospective study is required for any new methodological claim.


## 14. Preliminary researcher adjudication and provider cost planning

Researcher explicitly agreed with all 12 proposed qualification decisions
as preliminary researcher adjudication, not independent approval.
Independent review remains 0/12; the separate researcher handoff is not
a trusted fixture registry.

Researcher-reported authenticated OpenRouter metadata check returned both
predeclared model slugs. Catalogue Luna prompt/completion prices USD
0.20/1.20 per million tokens, Sol 4/20; higher-context tiers start at
272000 prompt tokens. No completion requests in this check. Current key
has USD 50 monthly cap, not the proposed dedicated USD 8 non-resetting
qualification cap. Remaining key allowance is not verified account balance.
No secret stored, no provider or scientific execution approval inferred.

Planning calculation for the Luna-only 108-trial C3/C4/C8 qualification:
36 trials per condition, assuming up to two Manager completions per trial
plus one Critic completion in C4, 252 total requests. At 4000 prompt and
2048 completion tokens per request, estimated token cost USD 0.8209152;
at 20000 prompt and 2048 completion tokens, USD 1.6273152. A provisional
USD .03/trial reserve is plausible at that latter context size with three
requests (USD .0193728 before margin), but is NOT a verified worst-case
bound. Catalogue prices are not independently verified route-specific
quotes. Excludes unexpected context growth, non-token fees and pricing drift.
Runtime enforces output ceiling, zero SDK retries and native-tool count;
HTTP request count and prompt-token ceilings are not explicitly bounded
by the inspected transport. A two-iteration MAF setting alone does not
establish a hard number of billable HTTP requests. Confirm actual call
bounds and conservative prompt accounting, or use a separately reviewed
request-budget control, before final reserve attestation. Do not change
the frozen scientific method or pin approvals prematurely.

Next: dedicated capped credential, supervisor/data-handling approval
(including metadata-only provider inputs), independent fixture review,
then final prospective runtime/source/fixture binding. No live agent
trials authorized by this note.


## 15. Request-budget guard and environment separation (28 November 2026)

New guard and provider-metering tests: 29 passed. Broader selected suite:
308 passed, 1 failed, 87 deselected. Failure was the historical October
exact pip-freeze comparison in test_phase8_runtime_v03.py, run in the
combined GPU qualification environment. Do not report 309/309. Researcher
subsequently verified historical lock SHA, all four required core package
versions, current qualification inventory SHA
500958915a8373cba64dfd446625b22bb1ab02bd1e58cb0cb34489b9cedb3911
(exact match to v0.2 packet), pip check clean, and all 22 frozen method
files unchanged. No matching historical installation located in the
searched phase8 environments. Historical exact replay remains unverified.

Added separate current-environment audit (43111cc), which verifies the
prior packet and current package names/versions and Python version. It
runs historical non-environment invariants with an explicitly mocked
historical freeze probe; this is NOT a replay of the historical environment.
Retain original historical test and lock intact. Run qualification tests
with explicit exclusion of that single incompatible environment test and
report exclusion alongside its previous failure.

Prospective HTTP request guard allows C3/C8 2 and C4 3 actual attempts,
24 KiB serialized request limit, 2048 output tokens and no image message
parts or web-search features. Proposed reserve USD .07/trial; not an
exact tokenizer/provider-price bound. External USD 8 non-resetting
credential verification and independent reviewer/provider authorization
still pending. No trusted pins or live trials.


## 16. Qualification evidence and Case 3 LoRA compatibility update (29 November 2026)

Researcher-reported current qualification regression run: 308 passed,
88 deselected (including explicit exclusion of the historical exact
environment test). Current package audit and pip check passed; historical
exact environment reproduction remains unverified. Prospective packet v0.3
SHA256 4ef2244dd1f5808b1f83c85d08c94539de863eb2e362a9e2f21637148f8a9f6f
at source 8fb8e503e780995b56e8278e64d478b698a4cf56.
Dedicated OpenRouter credential metadata reported limit USD 8, remaining
USD 8, no reset, zero usage and zero completion calls at verification.
This is point-in-time cap evidence, not authorization or verified account
balance. Independent review workspace prepared. Trust pins remain unset;
0/12 independent approvals and 0/108 registered live agent trials.
Final release needs fresh source binding and approval; do not overwrite
the prospective packet.

External metadata-only reasoning audit: 11/12 strict decision agreement,
8/9 unique request agreement, 7/7 executable capability selections.
Q12 (missing training data) ABSTAIN versus frozen CLARIFY; preserve both
the original label and audit disagreement. No independent image review
or model performance established. The current benchmark is a contract
qualification set, not evidence of advantage over deterministic routing.
See PHENOGUARD_EXTERNAL_REASONING_AUDIT_20261129.md (bf9500b).
External model identity and Stage B response outstanding.

Case 3 LoRA compatibility: researcher-reported Slurm job 65439 completed
0:0 on dart, RTX A4000, torch 2.4.1+cu121, 33s allocation elapsed,
3.6378895305097103s model loading/inference. Adapter revision
1b2f6bfd4ccb0f28bfe8757f8468161cfa7104be; currently pinned base
facebook/dinov2-base revision f9e44c814b77203eaa57a6bdbbd535f21ede1415.
Historical training-time base revision unknown. Seven labels recovered
from adapter processor; classifier weight shape [7,1536], bias [7].
Verified 50 saved adapter tensors after load, one base and one adapter
load; predicted NPK_ (ID 4), softmax score 0.501172661781311 on the
same official README montage used for the full-FT smoke. Not a labelled
test example or evidence of accuracy. Initial classifier initialization
warning precedes adapter load; no claim that randomly initialized head
was used for final inference. Update-check warning means no absolute
network-isolation claim, though no provider completions reported.
Preparation SHA256
8b6403e3bcd082d3daf1f319b69c5d20051c64c2b534cdeffffc7956f8285869;
execution evidence SHA256
71c04668073719fa0b738cfb6222ab8d5368cf3a346d7d9af5cf242cbfe49da3;
result CSV SHA256
5c2a186d26365286f9fbee08439866653f04e71c3aa7def2a0c74faf2bbb53fd;
historical classification source SHA256
79a57555d0c21ca820625679d2f35e24147cea348f8b012ea9c9db4a6eb44faf.
Evidence path results/maf_gpu_case3_lora_pinned_official_sample_v0.1/gpu_execution_evidence.json.
New script ddb410f, method freeze passed before submission. No frozen method
changes or model-zoo additions. Local prepared dataset absent and cached
authenticated Hugging Face metadata returned 404 for original dataset.
Phase 5 historical training remains incomplete; seek original data/split
and training-time base identity from collaborator or explicit supervisor
scope decision. No further compatibility runs needed absent new evidence.

Priority: separate prospective task-conditioned scientific validity study,
with independently adjudicated scientific endpoints and strong information-
matched conventional alternatives. No extra retrospective searches for
positive results; no paid qualification until approved release. Existing
qualification evidence must not be confused with new method efficacy.
