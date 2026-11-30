# IJCAI method-selection gate — 30 November 2026

Internal AI-assisted research audit and planning note, NOT manuscript text,
approved protocol, new method, independent review, or performance evidence.
Human authors must independently decide and verify all scientific content.
No changes to Phase 7 freeze, fixture trust, qualification or execution approvals.

## Confirmed implementation boundary
Read scripts/research/phenoguard_probe_selection_v01.py and
phenoguard_measurement_probe_v01.py. Job 65507 report (researcher-reported
SHA256 fa12875f135a96430dd4b4ad26d9216c687f8af2624fdc0537a88eec0eb71f94)
is an exposed-development, one-shot, identity-conditioned single-query
comparison. It chooses subsets and aggregators jointly. Two different
measurement queries may choose different subsets: the cost of executing
both is the union of their probe sets, not three passes in general.
At five passes the difference is aggregation, not probe selection.
The previous 40% fewer-pass comparison applies only to one requested
target versus five-pass uniform mean. No measured equivalence or latency win.
Area deteriorates versus single-pass ridge; count dominates normalized MSE.
Do not tune another candidate on these plants to force a win.

## Closest existing research to review before selection
- Learning Loss for Test-Time Augmentation (NeurIPS 2020):
  https://proceedings.neurips.cc/paper/2020/hash/2ba596643cbbbc20318224181fa46b28-Abstract.html
  Instance-specific loss prediction and transformation selection established.
- A Survey on Active Feature Acquisition Strategies (IJCAI 2026):
  https://ijcai.org/proceedings/2026/860
  Sequential cost-aware acquisition, stop/predict, planning and action-value
  policies established. Treat transformed model outputs as acquired features;
  assess whether proposed method reduces to ordinary active feature acquisition.
- Active Feature Acquisition with Generative Surrogate Models (ICML 2021):
  https://proceedings.mlr.press/v139/li21p.html
  Inference-time feature acquisition via model-based information value.
- Controllable Dynamic Multi-Task Architectures (CVPR 2022) and Efficient
  Controllable Multi-Task Architectures (ICCV 2023): adjustable inference
  cost/task importance and shared architectures established.
  https://openaccess.thecvf.com/content/CVPR2022/html/Raychaudhuri_Controllable_Dynamic_Multi-Task_Architectures_CVPR_2022_paper.html
  https://openaccess.thecvf.com/content/ICCV2023/html/Aich_Efficient_Controllable_Multi-Task_Architectures_ICCV_2023_paper.html
- Conformal Thinking (ICML 2026): risk-controlled adaptive early stopping
  under computation budgets established. https://proceedings.mlr.press/v306/wang26hd.html
- Learn then Test: risk calibration via multiple testing, not a new guarantee
  from this project. https://arxiv.org/abs/2110.01052
- Gomes and Zheng, CVPPA 2021: plant segmentation/counting TTA/certainty
  https://www.cs.usask.ca/faculty/stavness/cvppa2021/abstracts/Gomes_24.pdf
Screen of abstracts/descriptions and implementation boundaries only.
Full-text equivalence audit and faithful baseline implementations outstanding.
Do not claim novelty for the conjunction of familiar components by itself.

## Required human decision by 3 December
A. Retain one-shot selector as frozen development reference.
B. Consider only author-approved, distinctly justified query-aware
   compute/evidence allocation hypothesis, with structured single-target
   and bundled area/count requests, common cache available to every policy,
   and per-target risk/coverage criteria. No novelty credit for caching,
   risk calibration, generic acquisition or application alone.
C. If no substantive distinction from AFA/TTA survives, choose a diagnostic
   scientific validity study with meaningful independent evidence rather
   than rebrand conventional selection. No guaranteed venue acceptance.
Track choice is pending; AI4Science full CFP was not yet published on
official page at audit, main-track abstract 4 Jan and full paper 11 Jan.
https://2027.ijcai.org/ijcai-2027-call-for-papers-main-track/
https://2027.ijcai.org/ijcai-2027-call-for-papers-ai4science/
IJCAI generative AI policy (updated 11 Nov 2026) prohibits generating
new submission content; authors write their own text/ideas/arguments/
analyses/references. Label and describe permitted AI research outputs.
https://ijcai.org/generative_ai_policy/

## Prospective release checklist
- Independent domain expert fixes visible leaf count, projected pixel
  fraction, measurement tolerances, request semantics, failure labels and
  minimum report coverage; no physical area or biomass inference.
- 253 candidate unexposed plants are not approved test data. Audit the
  exact archive and source terms (public HF card says CC BY 4.0, verify
  against locally acquired archive and applicable terms); source-level
  model provenance suggests A1/A4 CVPPP training but exact pinned
  a75bc3d595148ebc62afad7c9800908279e7aea8 training manifest unresolved.
  https://huggingface.co/datasets/rick77a/PhenoLeaf_TS
  https://huggingface.co/fengchen025/arabidopsis_leaf-instance-segmentation_cvppp2017-a1a4_m2fb_fullft
- Independent custodian assigns biological plant/genotype-disjoint
  calibration and evaluation roles; no overlap with 65 exposed plants.
  Do not call same-dataset unseen specimens cross-domain generalization.
  No sample counts fixed until grouping, eligibility and power assessed.
- Choose primary endpoint, meaningful margin, confidence procedure and
  comparator before outcomes. Measure per-target error, risk among
  reports, coverage, all-attempt utility and unique forward passes.
  Compare actual wall latency separately including acquisition overhead.
  Treat genotype/plant clustering honestly; iid risk bounds require
  justified sampling/exchangeability. No guarantee under arbitrary shift.
- Baselines: identity ridge, all five mean and best calibrated aggregation,
  fixed shared, fixed measurement-specific, learned shared, frozen
  learned task, adapted Learning Loss, standard greedy AFA and cache-aware
  independent target policies. All share action menu/observables/cache.
  Distinguish adaptation from faithful reproduction.
- Use existing cache only for read-only structural accounting of
  selected probe union (no new fit, no new policy ranking). Future replay
  must expose only acquired outputs. Count failure/abstention separately
  and prevent hidden unused probe features entering selection.
- Separate 108 registered C3/C4/C8 qualification trials remain blocked
  pending independent 12-case review and runtime/budget signoff.
  They are not validation of the new candidate.
- Supervisor and independent review are necessary before prospective
  inference; record timestamp, reviewer and exact approved protocol hash.

No readiness uplift from this note alone. Last researcher-reported
paper scorecard: 34.50%, Phase 2 65%, 1/9 phases closed. The older
18 November engineering-weighted scorecard on the branch is a different
accounting scheme, not a directly comparable progress update.
