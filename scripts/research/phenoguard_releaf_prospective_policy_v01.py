"""Freeze calibration-only conventional policies and a candidate evaluation plan.
No evaluation image/label reads, inference, agent calls, or release authority.
Internal AI-assisted research planning. Cutoffs are nominal, not guarantees.
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_releaf_calibration_benchmark_v01 as cal

SCORE_SHA="fb81dc0ba441521a9e683b98c6582573fd1aeb185f2d09d08019b04f6c8db953"
RISK_SHA="630d13a1bc36369b83cdab12c9b1514b9134c553f71403f85d12ec8e2e0f5af1"
CAL_SHA="062f20c272cbcd6cbcca32c389115f5ec372088db0442f676b8237816d6b6565"
PLAN_SHA="112d8444adedad044aac4c91b964d42c953fa2d82763710744cebb243db1f60d"
INFER_SHA="3cf8562de4205421b99e8c81749497633908a923eb402001417cadf843ea5411"
OUT=cal.ST/"releaf_prospective_protocol_v0.1"
need=cal.need
sha=cal.sha
read=cal.read
write=cal.write

def contingency(ok):
    ok=np.asarray(ok,bool)
    need(ok.ndim==2 and ok.shape[1]==2,"correctness shape")
    a,b=ok.T
    return {"both":int((a&b).sum()),"area_only":int((a&~b).sum()),
            "count_only":int((~a&b).sum()),"neither":int((~a&~b).sum()),
            "discordant":int((a!=b).sum()),"scoreable":len(a)}

def decision_vectors(policy,features):
    x=np.asarray(features,float)
    need(x.ndim==2 and x.shape[1]==6 and np.isfinite(x).all(),"feature schema")
    r=cal.pred(policy["ridge_model"],x)
    c=policy["cutoffs"]
    return {"unconditional":np.ones((len(x),2),bool),
            "mean_confidence":np.repeat((-x[:,0]<=c["mean_confidence"])[:,None],2,axis=1),
            "min_confidence":np.repeat((-x[:,1]<=c["min_confidence"])[:,None],2,axis=1),
            "shared_ridge":np.repeat((r.mean(1)<=c["shared_ridge"])[:,None],2,axis=1),
            "task_ridge":r<=np.array(c["task_ridge"])}

def summarize_decisions(rows):
    # Each row: group, scoreable, correctness and deployable report mask.
    # Unknown reference labels remain unknown; inference failures never report.
    # Report symmetric loss only on scoreable rows, with coverage over all.
    g=defaultdict(list)
    for r in rows:g[r["group"]].append(r)
    def totals(rs):
        n=len(rs); known=np.array([r["scoreable"] for r in rs],bool)
        d=np.array([r["report"] for r in rs],bool)
        v=np.array([r["correct"] if r["scoreable"] else [False,False] for r in rs],bool)
        k=known[:,None]
        bad=(d&~v&k).sum(0);good=(d&v&k).sum(0)
        labeled=(d&k).sum(0)
        return {"registered":n,"scoreable":int(known.sum()),"reports":d.sum(0).tolist(),
            "unknown_reference_reports":(d&~k).sum(0).tolist(),
            "correct_reports":good.tolist(),"incorrect_reports":bad.tolist(),
            "coverage":(d.sum(0)/n).tolist(),
            "correct_report_fraction_all_registered":(good/n).tolist(),
            "incorrect_report_fraction_among_scoreable_reports":[float(b/l) if l else None for b,l in zip(bad,labeled)],
            "symmetric_decision_error_scoreable":((d!=v)&k).sum()/int(2*known.sum()) if known.any() else None}
    result=totals(rows)
    per=[totals(v) for _,v in sorted(g.items())]
    result["session_equal_coverage"]=np.mean([v["coverage"] for v in per],0).tolist()
    result["session_equal_correct_report_fraction"]=np.mean([v["correct_report_fraction_all_registered"] for v in per],0).tolist()
    valid=[v["symmetric_decision_error_scoreable"] for v in per if v["symmetric_decision_error_scoreable"] is not None]
    result["session_equal_symmetric_decision_error_scoreable"]=float(np.mean(valid)) if valid else None
    return result

def selftest():
    need(contingency([[1,1],[1,0],[0,1],[0,0]])=={"both":1,"area_only":1,"count_only":1,"neither":1,"discordant":2,"scoreable":4},"contingency")
    rows=[{"group":"a","scoreable":True,"correct":[True,False],"report":[True,True]},
          {"group":"a","scoreable":False,"report":[False,True]},
          {"group":"b","scoreable":True,"correct":[True,True],"report":[False,False]}]
    z=summarize_decisions(rows)
    need(z["reports"]==[1,2] and z["unknown_reference_reports"]==[0,1] and z["correct_reports"]==[1,0] and z["incorrect_reports"]==[0,1],"denominators")
    need(abs(z["symmetric_decision_error_scoreable"]-.75)<1e-12,"decision loss")
    print("PROSPECTIVE_POLICY_SELFTEST_PASS=true")

def freeze():
    need(sha(Path(cal.__file__))==CAL_SHA,"calibration code drift")
    calrows=cal.guard()
    _,_=cal.checked_plan(PLAN_SHA)
    rr=read(cal.OUT/"inference/receipt.json",INFER_SHA)
    s=read(cal.OUT/"measurement_score.json",SCORE_SHA)
    r=read(cal.OUT/"risk_baselines.json",RISK_SHA)
    need(s["inference_sha256"]==INFER_SHA and s["plan_sha256"]==PLAN_SHA and s["scoreable"]==100 and s["model_succeeded"]==100 and s["reference_succeeded"]==100 and not s["evaluation_access"],"source score drift")
    need(r["measurement_score_sha256"]==SCORE_SHA and r["feature_order"]==cal.FEATURES and r["tolerances_exploratory"]==cal.TOL.tolist(),"risk source drift")
    rows=s["rows"]
    need(len(rows)==100 and len({v["id"] for v in rows})==100 and len({v["group"] for v in rows})==60,"calibration inventory")
    need(set(v["group"] for v in rows)==set(v["group"] for v in calrows),"calibration group drift")
    x=np.array([v["features"] for v in rows]);e=np.array([v["errors"] for v in rows])
    need(x.shape==(100,6) and e.shape==(100,2) and np.isfinite(x).all() and np.isfinite(e).all(),"calibration data")
    tab=contingency(e<=cal.TOL)
    need(tab=={"both":37,"area_only":14,"count_only":21,"neither":28,"discordant":35,"scoreable":100},"historical contingency mismatch")
    rebuilt=cal.fit(x,(e>cal.TOL).astype(float),cal.weights([v["group"] for v in rows]))
    for k in ("mean","scale","coef"):need(np.allclose(rebuilt[k],r["candidate_model"][k],rtol=1e-10,atol=1e-12),"refit differs")
    oof={v["id"]:v for v in r["oof_rows"]}
    need(len(oof)==100 and set(oof)=={v["id"] for v in rows},"OOF inventory")
    y=np.array([oof[v["id"]]["risk_scores"] for v in rows])
    need(y.shape==(100,2) and np.isfinite(y).all() and all(oof[v["id"]]["group"]==v["group"] for v in rows),"OOF group binding")
    def quant(v):return float(np.quantile(v,.5,method="higher"))
    cuts={"mean_confidence":quant(-x[:,0]),"min_confidence":quant(-x[:,1]),
          "shared_ridge":quant(y.mean(1)),"task_ridge":[quant(y[:,0]),quant(y[:,1])]}
    expected=r["candidate_oof_score_cutoffs"]
    need(np.allclose([cuts["shared_ridge"],*cuts["task_ridge"]],
                     [expected["shared"]["0.5"],expected["area"]["0.5"],expected["count"]["0.5"]],rtol=0,atol=1e-12),"OOF cutoff mismatch")
    obj={"scope":"FROZEN_CANDIDATE_CONVENTIONAL_POLICIES_NOT_RELEASE",
         "calibration_score_sha256":SCORE_SHA,"risk_baselines_sha256":RISK_SHA,
         "calibration_script_sha256":CAL_SHA,"script_sha256":sha(Path(__file__)),
         "split_sha256":cal.SPLIT_SHA,"checkpoint_sha256":cal.q.WEIGHT_SHA,
         "features":cal.FEATURES,"ridge_model":r["candidate_model"],
         "tolerances_descriptive":cal.TOL.tolist(),"cutoffs":cuts,
         "cutoff_rule":"report when score <= calibration cutoff; ties included",
         "nominal_coverage":.5,"fit_note":"Ridge full calibration fit with OOF cutoffs; score scale may shift. No risk or coverage guarantee.",
         "calibration_contingency":tab,"evaluation_access":False,"approval":False}
    OUT.mkdir(mode=0o700,exist_ok=True)
    p=OUT/"frozen_candidate_policy.json"
    if p.exists():need(json.loads(p.read_text())==obj,"existing candidate differs")
    else:write(p,obj)
    split=read(cal.BASE/"provisional_split_PRIVATE.json",cal.SPLIT_SHA)
    ev=[v for v in split["rows"] if v["proposed_role"]=="evaluation"]
    need(len(ev)==245 and len({v["group"] for v in ev})==113 and len({v["species"] for v in ev})==23 and not any(v["reference_audit"] for v in ev),"evaluation inventory")
    plan={"scope":"PROPOSED_PUBLISHED_ANNOTATION_AGREEMENT_STUDY_NOT_RELEASE",
          "policy_sha256":sha(p),"split_sha256":cal.SPLIT_SHA,
          "registered_crops":245,"groups":113,"species":23,"primary_calibrated_species_crops":200,
          "evaluation_only_species":[14,22,26],"evaluation_only_species_crops":45,
          "primary_diagnostic":"exactly one of area and count within 10 percent and 2 leaves, among scoreable pairs; report denominator and unknowns",
          "continuous_endpoints":["relative projected union pixel area error for nonzero reference area","absolute annotated visible instance count error"],
          "sensitivity_grid":{"area":[.05,.1,.2],"count":[1,2,3]},
          "primary_descriptive_policy_contrast":"task_ridge versus shared_ridge at fixed calibration-derived nominal 50 percent cutoffs, symmetric decision error among scoreable pairs, report coverage and correct-report fractions over all registered crops",
          "analysis":"report crop-weighted and session-equal summaries separately; whole-session paired bootstrap descriptive only; no evaluation-derived threshold fitting or matched-coverage claim",
          "species_subgroups":"20 calibration-represented species and 3 evaluation-only species separately; no per-species generalisation claim for singleton sessions",
          "reference_claim":"agreement with published model-assisted annotations only unless independently adjudicated",
          "failure_handling":"retain all attempts; inference failures no report; unknown reference correctness not fabricated",
          "biological_independence_verified":False,"checkpoint_independence_cleared":False,
          "human_review_complete":False,"protocol_approved":False,"evaluation_released":False}
    pp=OUT/"proposed_evaluation_plan.json"
    if pp.exists():need(json.loads(pp.read_text())==plan,"existing plan differs")
    else:write(pp,plan)
    print(json.dumps({"calibration_contingency":tab,"cutoffs":cuts,"proposed_evaluation":plan},indent=2))
    print("FROZEN_CANDIDATE_POLICY_SHA256="+sha(p))
    print("PROPOSED_EVALUATION_PLAN_SHA256="+sha(pp))
    print("PROSPECTIVE_CANDIDATE_FREEZE_PASS=true")

if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","freeze"));a=p.parse_args()
    selftest()
    if a.mode=="freeze":freeze()
