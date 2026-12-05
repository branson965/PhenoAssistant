# Shared-evidence structural audit — 30 November 2026

Internal AI-assisted evidence accounting; not author-approved manuscript content.
Researcher-reported Plato output: PHENOGUARD_SHARED_EVIDENCE_AUDIT_PASS=true.
Source selection_v0.1.json verified SHA256
fa12875f135a96430dd4b4ad26d9216c687f8af2624fdc0537a88eec0eb71f94.
No new fitting, inference, held-out specimen access or latency measurement
reported. First shell attempt failed outside repository; corrected audit passed.

| Policy | 3-pass plants | 4-pass plants | 5-pass plants | Total unique passes | Mean | Prior normalized RMSE |
|---|---:|---:|---:|---:|---:|---:|
| fixed shared | 63 | 0 | 0 | 189 | 3 | .284561986 |
| fixed task | 21 | 42 | 0 | 231 | 3.666667 | .283917311 |
| learned shared | 63 | 0 | 0 | 189 | 3 | .277275486 |
| learned task | 11 | 39 | 13 | 254 | 4.031746 | .271909504 |
| full uniform mean | 0 | 0 | 63 | 315 | 5 | .271059750 |

Full uniform cost follows fixed action menu, not separately executed audit.
Learned task fold histograms (3,4,5): (0,15,6), (7,10,4), (4,14,3).
Learned task vs shared: 65 more unique passes, 34.39% higher count, 1.94%
lower aggregate normalized RMSE. 52/63 plants require >3 passes; 13/63
require all five. Savings vs full five-pass mean 61/315=19.37%, not 40%
for bundled requests. No latency or equivalence claim. Accounting assumes
identical image/model/postprocessing and reusable transformed outputs.
No new statistical inference: same previously exposed 63 plants.

## Implications and design confound
Existing shared selector ties both the probe subset AND aggregator between
targets. A necessary stronger conventional baseline shares the subset while
allowing separate measurement-specific aggregation, using the same
development-only information and costs. This is a comparator requirement,
not a proposed novel algorithm. Include one-pass calibrated area plus
count-specific selection with shared identity, and give all competitors
identical caching. Joint cost penalty motivates a test, not an established
method advantage. No additional development tournament authorized here.
If no author-approved novel mechanism survives AFA/TTA equivalence audit,
retain a diagnostic study with independently supported claims.

## Prospective provenance corrections
The locally acquired archive is pinned to rick77a/PhenoLeaf_TS revision
ee4c8dac44593a69c8a72e1ca09d686133161d92, archive SHA256
608c7b07125281fb92517182c0873d1a9c87d696e2adedcb11c002173887de2f,
inventory SHA256 9f5acca765bf046461e702001ed3eae794027a471784fc6565a78660b36d0c92.
Existing acquire script requires custom academic terms, API license other,
and prohibits redistribution/commercial use in its recorded scope.
Do not apply a current public card licence to these pinned bytes without
explicit source confirmation; linked LICENSE.md must be reviewed.
Reciprocal prepare script selected three plants per genotype for all 21
genotypes. Hence all 21 genotypes were already exposed during development;
the 253 candidates cannot constitute novel-genotype evaluation relative
to this development history. Use plant-disjoint calibration and evaluation
with predeclared genotype blocking if approved; clearly label same-source
new-specimen evaluation, not independent domain or unseen genotype transfer.
The two extra inspection-exposed plant identities must be bound into an
exclusion receipt by an independent custodian before split selection.
No candidate data opened by this audit.
Public source paper describes 318 plants/21 genotypes and the original
PhenoAssistant paper describes CVPPP A1/A4 fine-tuning. Exact model
training manifest, potential overlap, rights to compare CVPPP images,
and independent custodian/domain reviewer approval remain outstanding.
https://pisyntor.github.io/PhenoLeaf-TS/
https://www.plant-phenotyping.org/CVPPP2017-challenge
https://doi.org/10.1038/s41467-026-71090-y

Next: metadata-only pin/terms receipt; request checkpoint author manifest
and independent specimen/measurement review. No change to frozen Phase 7
or 108 qualification trial gates. No held-out inference authorized.
Progress baseline 34.50%, Phase 2 65%, 1/9 closed; no numerical uplift
for a structural diagnostic alone.
