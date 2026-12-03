"""Standalone synthetic engineering regression audit for frozen PhenoGuard.
No model, biological fixture, provider, protected data, or empirical efficacy.
Candidate adapters are local to this script, never installed in native runtime.
Original code remains intact. Run from repository root.
"""
from pathlib import Path
import hashlib,json,math,os,sys
from numbers import Real
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.phenoguard.checker import assess_scientific_applicability
from research.phenoguard.contracts import (
    ApplicabilityConstraint,ConstraintSeverity,ScientificOperatingEnvelope,
    ScientificRequestContext,ApplicabilityDecision)
from research.phenoguard.post_validation import (
    validate_phenotype_records,validate_statistical_claim)
OUT=ROOT/"data/_staging/phenoguard_contract_boundary_audit_v0.1"
def need(c,msg):
    if not c:raise AssertionError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):
    with p.open("x") as f:json.dump(x,f,indent=2,allow_nan=False);f.write("\n")
def env(required=(),severity=ConstraintSeverity.HARD):
    return ScientificOperatingEnvelope(
        capability_id="synthetic-contract-fixture",
        scientific_task="synthetic count",
        constraints=(ApplicabilityConstraint(field="species",allowed_values=("fixture-a",),
                    severity=severity,rationale="Synthetic contract rule, not biological expertise."),),
        required_context_fields=required,
        output_semantics="synthetic numeric value",provenance="synthetic",
        version_or_checkpoint="synthetic-v1")
def req(species=None,task="synthetic count"):
    return ScientificRequestContext(scientific_task=task,species=species)
def strict_assess(e,r):
    # Fail closed on unknown hard conditions. Known hard mismatches still abstain.
    required=tuple(dict.fromkeys((*e.required_context_fields,
        *(c.field for c in e.constraints if c.severity is ConstraintSeverity.HARD))))
    # Revalidate copied contract rather than relying on unchecked model_copy updates.
    data=e.model_dump();data["required_context_fields"]=required
    return assess_scientific_applicability(ScientificOperatingEnvelope.model_validate(data),r)
def strict_phenotype(records):
    # Nonempty is a requirement of THIS synthetic measurement report contract;
    # an empty collection might be legitimate for other workflows.
    if not records:return False
    return validate_phenotype_records(records).safe_to_report
def strict_stat(**kw):
    # This particular grounding contract pins the original default tolerance.
    # Different reporting precision requires a separately specified contract.
    tol=kw.pop("absolute_tolerance",1e-12)
    if isinstance(tol,bool) or not isinstance(tol,Real) or not math.isfinite(tol) or not 0<=tol<=1e-12:
        return False
    return validate_statistical_claim(absolute_tolerance=tol,**kw).safe_to_report
def main():
    os.umask(0o077)
    need(not OUT.exists(),"preserve original receipt")
    cases=[]
    def add(name,old,new,expected,kind):
        cases.append({"case":name,"category":kind,"frozen_behavior":old,
                      "candidate_behavior":new,"expected_candidate":expected,
                      "candidate_matches":new==expected,
                      "frozen_matches_expected":old==expected})
    for name,e,r,exp in (
        ("unknown_hard_not_explicitly_required",env(),req(),"CLARIFY"),
        ("unknown_hard_explicitly_required",env(("species",)),req(),"CLARIFY"),
        ("known_hard_match",env(),req("fixture-a"),"EXECUTE"),
        ("known_hard_mismatch",env(),req("fixture-b"),"ABSTAIN"),
        ("wrong_task",env(),req("fixture-a","different"),"ABSTAIN"),
        ("unknown_soft_optional",env(severity=ConstraintSeverity.SOFT),req(),"EXECUTE"),
        ("known_soft_mismatch",env(severity=ConstraintSeverity.SOFT),req("fixture-b"),"EXECUTE")):
        add(name,assess_scientific_applicability(e,r).decision.value,
            strict_assess(e,r).decision.value,exp,"applicability")
    for name,rows,exp in (
        ("empty_measurement_collection",(),False),
        ("valid_nonempty_measurement",({"leaf_count":3,"projected_leaf_area":8.0},),True),
        ("valid_zero_measurement",({"leaf_count":0,"projected_leaf_area":0},),True),
        ("negative_count",({"leaf_count":-1,"projected_leaf_area":8},),False),
        ("fractional_count",({"leaf_count":1.5,"projected_leaf_area":8},),False),
        ("missing_area",({"leaf_count":3},),False)):
        add(name,validate_phenotype_records(rows).safe_to_report,strict_phenotype(rows),exp,"measurement")
    for name,reported,tol,significant,exp in (
        ("exact_p_value",.01,1e-12,True,True),
        ("wrong_p_value_default",.99,1e-12,True,False),
        ("wrong_p_value_infinite_tolerance",.99,float("inf"),True,False),
        ("wrong_p_value_large_finite_tolerance",.99,1.,True,False),
        ("wrong_significance",.01,1e-12,False,False),
        ("valid_roundoff",.0100000000001,1e-12,True,True)):
        args={"tool_p_value":.01,"reported_p_value":reported,"alpha":.05,
              "reported_significant":significant,"absolute_tolerance":tol}
        add(name,validate_statistical_claim(**args).safe_to_report,strict_stat(**args),exp,"grounding")
    need(len(cases)==19,"fixture inventory")
    gaps=[x["case"] for x in cases if not x["frozen_matches_expected"]]
    candidate_pass=all(x["candidate_matches"] for x in cases)
    observed={"scope":"SYNTHETIC_ENGINEERING_REGRESSION_ONLY",
              "script_sha256":sha(Path(__file__)),
              "source_sha256":{p:sha(ROOT/"research/phenoguard"/p) for p in
                  ("checker.py","contracts.py","post_validation.py","provenance.py")},
              "cases":cases,"frozen_expected_mismatches":gaps,
              "candidate_cases_passed":sum(x["candidate_matches"] for x in cases),
              "candidate_all_pass":candidate_pass,
              "frozen_baseline_modified":False,"native_runtime_modified":False,
              "native_qualification_release":False,"protected_payload_reads":0,
              "provider_calls":0,"gpu_calls":0,"biological_efficacy_established":False,
              "novelty_established":False,
              "limitations":["Expected outcomes are explicit synthetic engineering policies, not expert biological gold.",
                  "Empty batch requirement and numerical tolerance cap are task-specific candidate contracts.",
                  "A passing fixture is not independent evaluation or evidence of broad scientific safety.",
                  "Candidate adapters are not integrated; do not change frozen baseline results."]}
    OUT.mkdir(mode=0o700);write(OUT/"receipt.json",observed)
    print(json.dumps(observed,indent=2,allow_nan=False))
    print("CONTRACT_BOUNDARY_RECEIPT_SHA256="+sha(OUT/"receipt.json"))
    if not candidate_pass:raise SystemExit(2)
if __name__=="__main__":main()
