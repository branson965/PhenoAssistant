"""Opt-in module integration and exact replay of frozen PhenoGuard engineering audit.
No model, biological fixture, provider, protected data, or empirical efficacy.
Candidate adapters are imported from a separate module, never enabled in native runtime.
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
PRE=ROOT/"data/_staging/phenoguard_contract_boundary_audit_v0.1/receipt.json"
PIN="3113285a397db1b9140806b8f47aed8109937e219f99de45322d285ba47b7d88"
OUT=ROOT/"data/_staging/phenoguard_contract_guards_integration_v0.1"
from research.phenoguard.contract_guards_v01 import strict_assess,strict_phenotype,strict_stat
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
def main():
    os.umask(0o077)
    need(not OUT.exists(),"preserve integration receipt")
    need(sha(PRE)==PIN,"prior receipt drift")
    prior=json.loads(PRE.read_text())
    need(prior["candidate_all_pass"] and prior["candidate_cases_passed"]==19,"prior fixture gate")
    need(all(sha(ROOT/"research/phenoguard"/p)==h for p,h in prior["source_sha256"].items()),"frozen module drift")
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
    need(cases==prior["cases"],"original fixture replay drift")
    extras=[]
    def check(name,ok):
        extras.append({"case":name,"passed":bool(ok)})
    e=env()
    before=e.model_dump()
    strict_assess(e,req())
    check("original_envelope_unchanged",e.model_dump()==before)
    data=e.model_dump()
    data["constraints"]=[
        *data["constraints"],
        {"field":"view","allowed_values":["top"],"severity":"hard","rationale":"Synthetic second constraint"},
    ]
    two=ScientificOperatingEnvelope.model_validate(data)
    check("second_hard_field_missing",strict_assess(two,req("fixture-a")).decision is ApplicabilityDecision.CLARIFY)
    check("known_mismatch_precedes_missing",strict_assess(two,req("fixture-b")).decision is ApplicabilityDecision.ABSTAIN)
    check("all_hard_fields_known",strict_assess(two,ScientificRequestContext(scientific_task="synthetic count",species="fixture-a",view="top")).decision is ApplicabilityDecision.EXECUTE)
    kw=dict(tool_p_value=.01,reported_p_value=.01,alpha=.05,reported_significant=True)
    check("zero_tolerance_exact",strict_stat(**kw,absolute_tolerance=0))
    check("nan_tolerance_rejected",not strict_stat(**kw,absolute_tolerance=float("nan")))
    check("boolean_tolerance_rejected",not strict_stat(**kw,absolute_tolerance=False))
    check("negative_tolerance_rejected",not strict_stat(**kw,absolute_tolerance=-1e-12))
    need(len(extras)==8,"additional fixture inventory")
    candidate_pass=all(x["candidate_matches"] for x in cases) and all(x["passed"] for x in extras)
    observed={"scope":"OPT_IN_CANDIDATE_MODULE_INTEGRATION_ONLY",
              "prior_receipt_sha256":PIN,"candidate_module_sha256":sha(ROOT/"research/phenoguard/contract_guards_v01.py"),
              "original_cases_exact_replay":True,"extra_cases":extras,"extra_cases_passed":sum(x["passed"] for x in extras),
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
                  "Candidate module is importable but not wired into the native runtime; do not change frozen baseline results."]}
    OUT.mkdir(mode=0o700);write(OUT/"receipt.json",observed)
    print(json.dumps(observed,indent=2,allow_nan=False))
    print("CONTRACT_GUARDS_INTEGRATION_SHA256="+sha(OUT/"receipt.json"))
    if not candidate_pass:raise SystemExit(2)
if __name__=="__main__":main()
