# Local LLM comparison and paper gate, 2 December 2026

Internal AI-assisted analysis of researcher-supplied terminal output, not
manuscript text. Authors must verify computations and write submission prose.
No new evaluation or spending authorization.

## Completed experiment

Jobs 65930 GPU and 65931 CPU completed 0:0; allocations 15m56s and 7s.
All 128 registered LLM attempts recorded, 116 parseable (52 direct, 64
extract-verify). Allocation times include startup, hashing and checkpoint
loading, not comparable per-policy latency. Earlier failed job 65916
did not reach inference. Version 0.2 used the complete P01 checkpoint
with recorded shard hash validation.

Receipt 8be07bf74dac7efe94c91f053d4efc50dd757e6191eb7d34026cd5ab64cf31d1
Score 082b40a6333b25dbc1939ee3335f4a083b58d4950b4cd657694282faf6de4bf3
Pack 2b26e54cd115fbd8d7154542317d5c3930e276a9740c8c7389942f91244be194
Template comparator 1554f6777fe5cd4e0f2b780718f9406d4d795b0a1bc60bd0658dd47e5638aa46
Runner commit 4c507900ad51b46baaf4d78a1f45890cb3d46e9d

64 cases, 32 matched pairs, 128 claims per condition, 8 source
calibration sessions. Gemma 3 4B IT, one greedy generation per case,
same available requests, units, evidence and rules. Direct condition
generates actions and numeric values; extract-verify condition classifies
quantity and delegates to deterministic verifier. Different output tasks
and formats; cannot isolate whether gains arise from shorter output,
arithmetic offload, semantic checks or a combination. Model does not
see typed quantity in either LLM condition.

| condition | parseable cases | actions correct /128 | exact claims /128 | exact cases /64 | exact pairs /32 |
|---|---:|---:|---:|---:|---:|
| Direct Gemma |52|78|62|13|2|
| Extract-verify |64|128|128|64|32|
| Typed deterministic ceiling |64|128|128|64|32|
| Exposed lexical comparator |64|128|128|64|32*|

*Lexical exact pairs implied by all 64 exact cases; not separately scored.
Lexical comparator was authored after exposure to the template wording.
It is a strong comparator on this set, not a general language parser.

Direct exact claim failure decomposition (mutually exclusive):
- malformed/unscorable response: 24/128 claims
- unsupported report among parseable claims: 19/128
- supported claim withheld among parseable claims: 7/128
- correct report/withhold action but incorrect numeric value: 16/128
- exact claim: 62/128

The 16 are inferred as 78 correct actions minus 62 exact claims.
The 19 unsupported reports are observed among parseable responses only;
malformed outputs are not certified safe. Do not call 19/128 a conditional
false-positive rate. Of 104 parseable claims, 62 exact (59.62%).
Extract-verify achieved 128/128 correct extracted types and exact claims.
No claim of risk-free scientific reporting or independent efficacy.

| family | direct exact claims /32 | extract-verify exact claims /32 |
|---|---:|---:|
| enumeration completeness |20|32|
| scale absence |15|32|
| scale binding |16|32|
| segmentation binding |11|32|

## Decisions and next human actions

Close exposed template experiment: it shows the failure of direct
generation and the usefulness of conventional verification, but no
advantage over a template-specific deterministic baseline. Do not retune,
add generated paraphrases to defeat the lexical comparator, or pool its
results with held-out ReLeaf measurements.

The numerical and language experiments answer different questions.
ReLeaf 94/245 discordance concerns numerical agreement against published
labels; the 64-case experiment concerns admissibility of model estimates
under stipulated evidence. No end-to-end agent guarantee follows.

Independently review the existing 9-image/12-case native qualification
worksheets; actual evidence IDs, date, scientific decisions, source rights
and confounds must be completed by humans. Their presence on disk is not
approval. 108 C3/C4/C8 trials remain gated; even successful qualification
would not constitute a fresh scientific evaluation.

For fresh cases, ask domain researchers for actual analysis requests and
the evidence available at decision time. Collect source provenance,
explicit intended scientific quantity, acceptable alternative outcomes,
necessary conditions, and why a naive callable pipeline would fail.
Do not supply the desired answer or model results to independent
reviewers. Do not manufacture evidence certificates. Freeze reviewer
labels, comparator, inference controls, and decision endpoint before
running. If no defensible difference over same-information rules or
distinct independently validated benchmark insight is established by
4 December, reassess venue/timing rather than claim methodological novelty.

Candidate prior art for author reading (abstract-level comparison,
not a full novelty clearance):
- SciValidityBench https://arxiv.org/abs/2610.34767
- DISCERN https://arxiv.org/abs/2609.33357
- Functionality, Evidence, Validation https://doi.org/10.1093/bib/bbag650
- IJCAI generative AI policy https://ijcai.org/generative_ai_policy/

Subjective readiness remains constrained by scientific design,
independent reference review, fresh benchmark and native execution.
No probability of acceptance inferred.
