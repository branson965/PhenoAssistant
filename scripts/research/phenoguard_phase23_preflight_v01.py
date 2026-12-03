"""Metadata-only phase 2/3 preflight; never opens study payloads or hidden gold.
This inventory is explicitly provisional. A valid schema is not author approval,
independent adjudication, a data-use licence, or permission to run evaluation.
"""
import hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_design_reference_v01 as ref
OUT=ROOT/"data/_staging/phenoguard_phase23_preflight_v0.1"
# All are exposed public documentation; no raw outcomes accessed for this preflight.
# Source-specific assignment laws, reference reproduction, and independence unknown.
SOURCES=[
 ("clewer.wheat","https://rdrr.io/cran/agridat/man/clewer.wheat.html","RCBD","PACKAGE_LICENCE_ONLY"),
 ("grover.rcb.subsample","https://search.r-project.org/CRAN/refmans/agridat/html/grover.rcb.subsample.html","subsampling","PACKAGE_LICENCE_ONLY"),
 ("yates.oats","https://kwstat.github.io/agridat/reference/yates.oats.html","split plot","PACKAGE_LICENCE_ONLY"),
 ("durban.splitplot","https://kwstat.github.io/agridat/reference/durban.splitplot.html","split plot","PACKAGE_LICENCE_ONLY"),
 ("gomez.splitplot.subsample","https://kwstat.github.io/agridat/reference/gomez.splitplot.subsample.html","documentation discrepancy","HOLD_DOCUMENTATION"),
 ("conservation-agriculture","https://doi.org/10.5061/dryad.pg4f4qs3c","RCBD; repeated years","CC0_DOCUMENTED"),
 ("seed-dormancy","https://doi.org/10.5061/dryad.r4xgxd2qc","blocked factorial; subsampling","CC0_DOCUMENTED"),
 ("snow-grazing","https://doi.org/10.5061/dryad.66t1g1kdv","eight replicate blocks, four treatments","CC0_DOCUMENTED"),
 ("nitrogen-drought","https://doi.org/10.5061/dryad.k0p2ngfp3","randomised nitrogen subplots","CC0_DOCUMENTED"),
]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    os.umask(0o077)
    if OUT.exists():raise ValueError("preserve preflight")
    math=ref.selftest()
    prior=ref.OUT/"receipt.json"
    if not prior.is_file():raise ValueError("run reference receipt first")
    r=json.loads(prior.read_text())
    # JSON converts tuples to lists: compare canonical JSON representations.
    if r["script_sha256"]!=sha(Path(ref.__file__)) or json.dumps(r["results"],sort_keys=True)!=json.dumps(math,sort_keys=True):
        raise ValueError("reference receipt mismatch")
    if len({s[0] for s in SOURCES})!=len(SOURCES):raise ValueError("duplicate source ID")
    rows=[{"candidate_id":i,"source":u,"documented_structure":d,"rights_documentation":l,
           "exposure":"PUBLIC_DOCUMENTATION_EXPOSED","role":"DEVELOPMENT_CANDIDATE_ONLY",
           "exact_assignment_law_verified":False,"raw_assignment_unit_mapping_verified":False,
           "independent_reference_verified":False,"trial_deduplication_verified":False,
           "independent_confirmatory_eligible":False}
           for i,u,d,l in SOURCES]
    criteria={
        "finite_design_reference_arithmetic":True,
        "four_decision_patterns_attainable":True,
        "prospective_primary_analysis_documented":True,
        "candidate_rights_documentation_inventory":True,
        "novel_contribution_established":False,
        "competing_benchmark_task_inventory_review_complete":False,
        "author_approved_final_claim":False,
        "actual_confirmatory_population_qualified":False,
        "independent_reference_review":False,
        "independent_custodian_authorisation":False,
        "final_effect_and_sample_plan_approved":False,
        "frozen_confirmatory_models_and_comparators":False,
        "native_agent_qualification_release":False,
    }
    receipt={"scope":"METADATA_ONLY_PROSPECTIVE_PREFLIGHT",
             "reference_receipt_sha256":sha(prior),
             "script_sha256":sha(Path(__file__)),
             "sources":rows,"candidate_sources":len(rows),
             "documented_cc0_candidates":sum(s["rights_documentation"]=="CC0_DOCUMENTED" for s in rows),
             "qualified_independent_studies":0,
             "criteria":criteria,"release_authorised":False,
             "decision":"HOLD",
             "protected_payload_reads":0,"source_payload_reads":0,"new_model_calls":0,
             "notes":["Criteria reflect current documented status, not automatically inferred scientific truth.",
             "Passing arithmetic does not qualify a dataset. CC0 documentation is preliminary source-level rights evidence.",
             "Public documentation does not prove allocation was uniform or that a binary contrast respects the original randomisation law.",
             "Prior 150-study power target is illustrative, not a mandatory sample size for every possible future design.",
             "No synthetic witness or prior closed cohort is released as independent confirmation."]}
    OUT.mkdir(mode=0o700)
    p=OUT/"receipt.json"
    with p.open("x") as f:json.dump(receipt,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(receipt,indent=2))
    print("PHASE23_PREFLIGHT_SHA256="+sha(p))
if __name__=="__main__":main()
