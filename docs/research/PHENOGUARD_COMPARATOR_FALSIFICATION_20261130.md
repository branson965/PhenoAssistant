# Conventional controls and exposure closure — 30 November 2026
Internal AI-assisted research record, not manuscript content or protocol approval.
Researcher-reported Slurm 65511 COMPLETED 0:0, pietro, 4 seconds, empty stderr.
Execution script SHA256 0067b1bd7a7317442355ba099c93d1c2504ae3912c7d7fadc28347ea96e6915a.
Exposure receipt SHA256 177db3cba1126dd7025af210a0c6d21f1117afc44ae795f80292c3ec17bd527a.
Comparator receipt SHA256 18bcaf43dc98805b9dd89b200652b6eeafbf78fc76879d4cb10015826a1689e5.
318 plants, 63 development, 2 additional inspection, 65 excluded, 253 candidates,
zero size/CRC suspects. Custodian and checkpoint independence remain open.
Historical replay and selection-invariance checks passed.

| Policy | Aggregate NRMSE | Area NRMSE | Count NRMSE | Unique passes |
|---|---:|---:|---:|---:|
| learned shared | .277275486176 | .054235030784 | .388358020266 | 189 |
| learned task | .271909504121 | .053584706720 | .380786339131 | 254 |
| identity ridge area + learned count | .271373469685 | .047842282862 | .380786339131 | 189 |
| shared subset separate aggregation | .271287821326 | .054090152087 | .379826828235 | 189 |

Hybrid dominates learned task on aggregate and area error and pass count,
ties count. It reduces passes by 65/254, about 25.59%. Shared-subset
control improves aggregate and count error but slightly worsens area.
Hybrid count result is the same selected count outputs, not independent
corroboration. No actual latency/equivalence/independent validation claim.
No extra GPU or provider calls. No further retrospective acquisition
variants; preserve all negative results. Recommendation: retire current
independent selector as primary novelty; retain conventional controls.
Human authors determine final contribution by 3 Dec.

## Next evidence gates
A candidate diagnostic study needs a substantive distinction beyond
already-established downstream-aware QC and failure detection:
https://doi.org/10.1007/s10278-026-02156-y
https://github.com/MIC-DKFZ/segmentation_failures_benchmark
and established multi-task phenotyping:
https://doi.org/10.3389/fpls.2020.00141
Do not claim novelty simply for measuring different errors or using risk-coverage.
Potential additional sources (metadata screen, not approved or acquired):
MSU-PID, 16 Arabidopsis plants/576 labelled images per modality; RGB suitable
for a small separate-source replication if licence, pairing, identity and
checkpoint provenance permit. https://cvlab.cse.msu.edu/project-pid-database.html
ALeRT, online 7 Nov 2026, top-view Arabidopsis rosette/leaf annotations;
availability, independent plant inventory, rights and training overlap
not established. https://www.sciencedirect.com/science/article/pii/S0168169926012184
No new candidate pixels or labels accessed. No Phase 7 or qualification
release changes. Prior paper readiness 34.50%; candidate exclusion and
conventional controls are closed local evidence tasks, not proof of novelty.
