"""Internal AI-assisted post-hoc analysis of CLOSED, already scored studies.
No new image/label access, inference, refitting, threshold optimisation,
provider calls, or release. Published-annotation agreement only.
Fixed cost grid is exploratory, not biological utility calibration.
"""
from pathlib import Path
import hashlib,json,os
import numpy as np
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/"data/_staging/external_source_metadata_v0.1"
EVAL=BASE/"releaf_external_evaluation_v0.1/score.json"
LLM=BASE/"phenoguard_claim_verification_dev_v0.1/local_gemma_v0.2/score.json"
LEX=BASE/"phenoguard_claim_verification_dev_v0.1/template_baseline_v0.1.json"
OUT=BASE/"phenoguard_closed_evidence_v0.1"
PINS={EVAL:"08ad7aa6c5f061c44bb13679056da60b3725d8ce930373f64b8c9188ae69627f",
LLM:"082b40a6333b25dbc1939ee3335f4a083b58d4950b4cd657694282faf6de4bf3",
LEX:"1554f6777fe5cd4e0f2b780718f9406d4d795b0a1bc60bd0658dd47e5638aa46"}
NAMES=("unconditional","mean_confidence","min_confidence","shared_ridge","task_ridge")
RATIOS=(0.25,0.5,1.,2.,4.)
AREA_WEIGHTS=(0.25,0.5,0.75)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    need(sha(p)==PINS[p],"closed source hash drift: "+p.name)
    return json.loads(p.read_text())
def loss(v,a,r,w):
    # Wrongly reporting an out-of-tolerance estimate costs r;
    # withholding an in-tolerance estimate costs 1. Correct decisions 0.
    # Normalize by max cost, preserving signs and bounds [0,1].
    return ((a&~v)*r+(~a&v))@np.array([w,1-w])/max(1,r)
def selftest():
    v=np.array([[True,False],[False,True]])
    a=np.array([[True,True],[False,False]])
    need(np.allclose(loss(v,a,2.,.5),[.5,.25]),"loss test")
    need(np.allclose(loss(v,v,1.,.5),[0.,0.]),"oracle test")
    print("CLOSED_EVIDENCE_SELFTEST_PASS=true")
def main():
    os.umask(0o077);selftest()
    e,l,x=load(EVAL),load(LLM),load(LEX)
    need(e["scope"]=="HELD_OUT_PUBLISHED_ANNOTATION_AGREEMENT_NOT_BIOLOGICAL_VALIDATION" and not e["independent_ground_truth"],"evaluation scope")
    rows=e["rows"]
    need(len(rows)==245 and len({r["id"] for r in rows})==245 and all(r["state"]==r["reference_state"]=="SUCCEEDED" and "errors" in r for r in rows),"row inventory")
    need(len({r["group"] for r in rows})==113,"session inventory")
    errors=np.array([r["errors"] for r in rows],float)
    need(errors.shape==(245,2) and np.isfinite(errors).all() and (errors>=0).all(),"error shape")
    v=errors<=np.array([.1,2.])
    need([int(v[:,0].sum()),int(v[:,1].sum()),int((v[:,0]!=v[:,1]).sum())]==[150,164,94],"published counts drift")
    a={}
    for k in NAMES:
        need(all(len(r["decisions"][k])==2 and all(type(z)==bool for z in r["decisions"][k]) for r in rows),"decision shape")
        a[k]=np.array([r["decisions"][k] for r in rows],bool)
    need(np.all(a["unconditional"]),"always policy")
    totals={k:{"correct_reports":(p&v).sum(0).tolist(),"incorrect_reports":(p&~v).sum(0).tolist(),
         "correct_withheld":(~p&~v).sum(0).tolist(),"incorrect_withheld":(~p&v).sum(0).tolist(),
         "coverage":p.mean(0).tolist()} for k,p in a.items()}
    need(totals["shared_ridge"]["correct_reports"]==[107,102] and totals["task_ridge"]["correct_reports"]==[116,98],"policy counts drift")
    groups=defaultdict(list)
    for i,row in enumerate(rows):groups[row["group"]].append(i)
    indices=[np.array(g) for _,g in sorted(groups.items())]
    n=np.array([len(g) for g in indices])
    draw=np.random.default_rng(20261203).integers(0,len(n),(10000,len(n)))
    def interval(z):
        s=np.array([z[g].sum() for g in indices]);m=s/n
        b=s[draw].sum(1)/n[draw].sum(1)
        return {"crop_equal":float(z.mean()),"crop_equal_descriptive_95":np.quantile(b,[.025,.975]).tolist(),
                "session_equal":float(m.mean()),"session_equal_descriptive_95":np.quantile(m[draw].mean(1),[.025,.975]).tolist()}
    grid=[]
    for w in AREA_WEIGHTS:
        for r in RATIOS:
            losses={k:loss(v,p,r,w) for k,p in a.items()}
            grid.append({"area_weight":w,"wrong_report_to_wrong_withhold_cost":r,
                "fixed_policy_mean_loss":{k:float(z.mean()) for k,z in losses.items()},
                "task_minus_shared":interval(losses["task_ridge"]-losses["shared_ridge"]),
                "task_minus_always":interval(losses["task_ridge"]-losses["unconditional"])})
    central=next(z for z in grid if z["area_weight"]==.5 and z["wrong_report_to_wrong_withhold_cost"]==1)
    need(abs(central["task_minus_shared"]["crop_equal"]+5/490)<1e-12,"symmetric replay")
    # Exact empirical equal-quantity break-even, not a policy threshold.
    always=totals["unconditional"];cross={}
    for k in ("shared_ridge","task_ridge"):
        t=totals[k]
        saved=sum(always["incorrect_reports"])-sum(t["incorrect_reports"])
        missed=sum(always["correct_reports"])-sum(t["correct_reports"])
        need(saved>0,"break-even undefined")
        cross[k]={"incorrect_reports_avoided":saved,"correct_reports_lost":missed,
                  "empirical_equal_weight_break_even_cost_ratio":missed/saved}
    d=l["results"]["direct"]["overall"];h=l["results"]["extract_verify"]["overall"]
    need(d["exact_claims"]==62 and h["exact_claims"]==128 and x["exact_claims"]==128,"LLM result drift")
    failure={"unscorable":d["unscorable_claims"],"unsupported_report_parseable":d["unsupported_reports_parseable_only"],
        "unnecessary_withhold_parseable":d["supported_withheld_parseable_only"],
        "correct_action_inexact_value":d["action_correct"]-d["exact_claims"]}
    need(sum(failure.values())==66,"failure decomposition")
    res={"scope":"POST_HOC_CLOSED_EVIDENCE_DIAGNOSTIC_ONLY","input_sha256":{str(p.relative_to(ROOT)):q for p,q in PINS.items()},
         "script_sha256":sha(Path(__file__)),"measurement_crops":245,"sessions":113,"published_reference_requests":490,
         "fixed_policy_counts":totals,"equal_weight_break_even":cross,"cost_grid":grid,
         "local_llm":{"direct":d,"extract_verify":h,"lexical_exact_claims":x["exact_claims"],"direct_failure_partition":failure},
         "limitations":["Exploratory cost ratios and quantity weights, not expert-approved utilities.",
          "Already exposed evaluation outcomes; no selection, fitting or prospective validation.",
          "Intervals descriptive over observed acquisition sessions, not independent plants; no multiplicity adjustment.",
          "Numerical agreement and constructed claim admissibility are separate studies, not pooled.",
          "No independent biological truth, actual agent efficacy or novelty established."],
         "new_image_reads":0,"new_label_reads":0,"gpu_calls":0,"provider_calls":0}
    OUT.mkdir(mode=0o700,exist_ok=True)
    f=OUT/"analysis.json"
    if f.exists():need(json.loads(f.read_text())==res,"existing analysis differs")
    else:
        with f.open("x") as stream:json.dump(res,stream,indent=2,allow_nan=False);stream.write("\n")
    print(json.dumps({"fixed_policy_counts":totals,"equal_weight_break_even":cross,
      "equal_weight_cost_grid":[z for z in grid if z["area_weight"]==.5],
      "direct_failure_partition":failure},indent=2))
    print("CLOSED_EVIDENCE_SHA256="+sha(f))
    print("CLOSED_EVIDENCE_ANALYSIS_COMPLETE=true")
if __name__=="__main__":main()
