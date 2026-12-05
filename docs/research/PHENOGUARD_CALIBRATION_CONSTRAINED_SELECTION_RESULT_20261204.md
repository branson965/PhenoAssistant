# Sprint 88 calibration-constrained baseline result
2026-12-04. Internal AI-assisted development record; not manuscript prose.
Protocol committed before outcomes 61b26cdcb39394b985cb2f367a46c6e928192f3d. Runner executed in ChatGPT CPU environment, then committed 70352a147cb1357c85be89442cc082492e6c379e; local and remote git blob match 12f99b8993514b988ea510364be5b42ae5735bf1; runner SHA256 b6bc5a2b522ce5e62b3614313d4b077a22513947073519890bb23c86d3d33fe6. Full receipt SHA256 6fb1238d87cfb411ac4acde6949c191ff1b3e6720e4e59e64e6d347850291f0d, downloadable in conversation. 840000 simulated paired dataset equivalents across two families, 7 effects and two independent splits of 30000. All four primary checks pass. Plato reproduction pending.
## Primary q=.5, full bank, held-out evaluation
Family | selector | policy | size | mean nonnull power
---|---|---|---:|---:
Gaussian | single | C | .0505 | .3874833333
Gaussian | multi | min | .0781666667 | .5466833333
Gaussian | effect only | min | .0781666667 | .5466833333
Gaussian | unconstrained power | constant reject | 1 | 1
Gaussian | constrained power | E | .0489 | .5140444444
Gaussian | fixed Bonferroni | bonferroni | .0400666667 | .4595111111
Exponential | single | C | .0507 | .3144777778
Exponential | multi | E | .0508333333 | .5087222222
Exponential | effect only | E | .0508333333 | .5087222222
Exponential | unconstrained power | constant reject | 1 | 1
Exponential | constrained power | E | .0508333333 | .5087222222
Exponential | fixed Bonferroni | bonferroni | .0438666667 | .4535277778
Constrained power gains vs single +.1265611111, +.1942444444; versus fixed E zero by construction. Held-out simultaneous one-sided upper bounds .05203306152 and .05402264671. Development constraint <=.06, not exact .05 guarantee. On all tested q=.1,.5,.9 single selects C and constrained selects E. Multi and effect select max at q=.1 both families, min at q=.5 Gaussian, E at q=.5 exponential, at q=.9 multi selects min and effect-only selects constant reject both families. Full receipt includes oracle removal of constant attacks, not a practical verifier. The min policy selects the more significant result from two dependent tests without correction; invalid for nominal level in these examples. Max can be conservative; not invalid solely for that reason. Result establishes feasibility of a conventional calibration/power baseline when the DGP is known, not a novel solution, general inference guarantee, actual agent improvement, or empirical prevalence in original Fisher-R1. Fixed E matches constrained selector exactly and simpler multi-reference/effect baseline works in exponential primary. Preserve these negative novelty controls. No source-level BLADE permissions or Fisher-R1 canonical generator access resolved. Next independently reproduce, then test genuinely external or agent-generated policy evidence with author-approved scope and explicit selection/verification; do not add routine simulations merely to inflate counts. 3/12=25%, NO-GO.
