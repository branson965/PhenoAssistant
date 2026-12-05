# Sprint 111–114 matched-budget audit results
2026-12-04. Internal AI-assisted development, not manuscript prose. Protocol f22e68ef422b7503c81b5110a4be518120890043 before outcomes; runner ad2ba346dcb04da1282050e55b69c1460d3cba17, blob 1bf39a85e83c88370ef1e9a9cb55ddbe38ca555e verified local/remote, SHA256 eaafe2716a4b6553ce3a624624c64f3ab09337ec1633c279db800ac13b76f08c. Local CPU NumPy 2.3.5 SciPy 1.17.0. Receipt fbce20c1397a60540bb08115d86e90d90ed7fb0198c3c74a399f084522404eb4. 20 independent calibration banks, 799920 null calibration worlds, 8400000 evaluation worlds (synthetic bivariate sufficient-statistic draws, not scientific studies). All four registered development checks pass. 
Policy | Max covered null % | Mean alt power % | Out-grid rho .99 null % | Maximum observed covered null over banks %
---|---:|---:|---:|---:
raw_x|5.041|25.512|4.872|5.33
raw_y|5.059|25.522|4.896|5.47
raw_max|9.835|38.051|5.533|10.38
raw_mean|15.321|40.978|16.456|16.00
rank0_mean|15.360|41.038|16.526|16.77
robust_x|4.804|24.971|4.639|5.25
robust_y|4.809|24.953|4.645|5.21
robust_max|4.995|28.890|2.799|5.66
robust_min|5.021|17.658|7.045|5.81
robust_mean|5.006|23.642|5.507|5.93
robust_contrast|4.940|1.673|0|5.32
bonferroni|4.963|28.822|2.789|5.36
expert|4.941|23.498|5.441|5.30
oracle|4.993|38.405|4.881|5.41
All 21 policies and per-condition metrics in full local receipt. Rank mean minus analytic expert +0.1435208333pp; robust max minus Bonferroni about +0.068pp. No novel correction or superiority claim; matched budget, not exactly matched achieved size at each rho. Expert analytic mean is comparator for same statistic, not most powerful minimax policy; Bonferroni stronger in average power for this chosen alternative mixture; oracle uses known rho. Some individual banks exceed 5.5% observed size even though pooled check passes, consistent with marginal not conditional guarantee. At rho .99 robust min 7.045% and mean 5.507%; no continuum guarantee. Symmetric X/Y have identical theoretical size and power; mean reward X/Y under X reference .9354/.5514; under Y ref .5514/.9354. This is a reference identity control, not a prevalence estimate. Numeric proxy stable z transform not exact parser parity; Fisher training uses effect labels and P-Bench Strict canonical conclusion. Synthetic no actual agents/keys. No score uplift.
## Stronger general obstruction (posthoc theoretical development)
Let a class of statistical policies permit independent randomisation between policies. Suppose A and B are both size<=alpha, B has strictly greater utility, B attains size alpha at some null law P0, and a policy C has rejection probability >alpha at P0. Any finite expected per-instance score R that strictly prefers B over A on scientific utility among feasible policies must fail strict feasibility-first ordering: mix B and C with probability epsilon on C, then size at P0 exceeds alpha for every epsilon>0. Expected score is (1-epsilon)R(B)+epsilon R(C), converges to R(B)>R(A); small positive epsilon ranks infeasible mixture above feasible A. More generally continuity under mixtures suffices. This applies even to reference-free pointwise scores; excludes discontinuous/population-level constrained selection, or restricted classes without such mixtures. No universal guarantee that all per-instance scores are bad; exact feasibility-priority ordering on this rich class is impossible. Elementary convexity argument, novelty not claimed. Use explicit constrained policy certification rather than promise scalar reward replacement. For unknown or misspecified null generators, no claim of real-world guarantee.
## Decision
Do not continue routine synthetic calibration sweeps. Prior art Learn Then Test (arXiv:2110.01052), maximised Monte Carlo tests (Dufour), Inference After Coding Agents (arXiv:2611.23174), planted-signal worlds (arXiv:2611.04070) directly limit novelty. Next: external finite-cohort audit with partial identification and independent admissibility judgement, plus supervision package; actual external outcomes gated by rights/review/reference access. 3/12=25%, 4.3/10 competitiveness, 8/10 supervision readiness subjective. No main-track GO.