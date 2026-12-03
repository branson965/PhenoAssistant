# Same-model evidence and novelty boundary
2026-12-03. Internal AI-assisted research planning, not submission text.

## Why this is the next bounded step
Sprint 43 used 44/11 plant rotations, Sprint 44 used 33/11/11. Comparing their measurement and decision metrics does not establish a controlled same-model discrepancy. The new CPU-only script at commit 67e6e72f35fa3818b9b8a5b35f1ab6d19de1b9f6 measures both on the existing Sprint 44 frozen predictions and decisions. No refitting, no new candidate, no promotion gate. Preserve all original results, all four thresholds and original cost. Conditional within-fold plant resampling is descriptive only because fitted models share training plants. Do not interpret the cost penalty alone as evidence of a measurement/decision mismatch. Primary interpretation is the comparison before acquisition cost, with plant-equal results as well as day-equal results.

## Prior-art boundary
- Robust Losses for Decision-Focused Learning, IJCAI 2024, https://ijcai.org/proceedings/2024/538: predictive loss is not generally the decision objective.
- Sufficient Decision Proxies for Decision-Focused Learning, IJCAI 2026, https://ijcai.org/proceedings/2026/260: distinction between prediction and decision error is established.
- Zhou et al. Plant Cell 2021, doi:10.1093/plcell/koab134: systematic phenotyping errors can affect downstream genetic analyses; multi-angle measurement is discussed.
- Wang et al. PNAS 2020, doi:10.1073/pnas.2001238117: correction of inference using predicted outcomes.
- POP-GWAS, Nature Genetics 2024, doi:10.1038/s41588-024-01934-0: valid downstream inference under ML-imputed phenotypes.
These are novelty threats, not a comprehensive systematic review. No claim of novelty from ordinary error decomposition, additional view aggregation, decision-aware stopping, selective reporting or correcting predictive bias.

## Interpretation branches
A. If same-model plant-equal MSE improves but terminal loss does not, document a local empirical discrepancy under the frozen decision rule. Report day-equal result, fold heterogeneity and conditional resampling sensitivity, including disagreement. This observation by itself is not an IJCAI contribution.
B. If MSE does not improve or terminal loss improves, do not claim the discrepancy for this instrument. Report both quantities as observed; do not switch thresholds, models or costs to recover the desired narrative.
C. If plant-equal and day-equal conclusions differ, report weighting sensitivity rather than choosing the favorable estimand.

## Advancement conditions
No new experiment has been released. Before any independent campaign, the author must specify a single substantive claim not already demonstrated by the cited work, an identifiable scientific estimand (not just artificial thresholds), a reference and source with appropriate replication, and a frozen comparison against established methods. If the claim is methodological, require a demonstrated advantage against strong conventional comparators. If empirical, require a specific falsifiable prediction or practical implication beyond a known generic phenomenon. Source independence and venue-specific AI-use policy must be verified. The AI4Science full CFP remains inaccessible in the browser; main track is not ready. No assumption that an alternative venue guarantees acceptance. Keep 253 original protected plants closed and original native-agent qualification requirements intact. Author writes any submitted manuscript consistent with current venue policy.

## Progress
Historical programme estimate 46.50% is not an acceptance probability. Report completion of the actual controlled-comparison task once receipt is verified; do not raise the estimate solely because another script was written. No new GPU job or model-training campaign.
