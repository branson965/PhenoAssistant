"""Independent scalar scoring qualification (internal AI-assisted research).
No model inference, no policy fitting. Smoke joins only existing exposed refs.
Prospective scoring requires a separate human-approved hash-bound release.
This is a diagnostic measurement scorer, not an approved scientific protocol.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import sys
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_identity_runner_v01 as runner
from scripts.research import phenoguard_diagnostic_evidence_pack_v01 as diag

ST=ROOT/"data/_staging"
SMOKE=ST/"phenoguard_identity_runner_smoke_v0.1"
SMOKE_SHA="3b10e58b8222ce0f2005bca5529e90cd1a68a5dd8202cabab721855e67dbd77d"
RUNNER_SHA="f201af4a02fb434837cf5a2bce5a5b34329c219fde0051d4d12db55f6e81c86a"
PREFLIGHT_SHA="a26862c2fb28bb38ea4707e46e3ea5af8f6adf16ddb00520675d011cbba6672a"
CHRONOLOGY_SHA="3e31bddaa587a3a036c135464362e006b30b4b881332776b7cde69e820903a28"
sha=runner.sha
read=runner.read

def fail(msg):raise ValueError(msg)
def index(rows):
    result={}
    for r in rows:
        i=r["id"]
        if not isinstance(i,str) or not runner.ID_RE.fullmatch(i) or i in result:fail("invalid/duplicate id")
        result[i]=r
    return result
def load_terminals(folder,receipt_sha,images):
    receipt=read(folder/"receipt.json",receipt_sha)
    m=read(folder/"run_manifest.json",receipt["run_manifest_sha256"])
    if m["runner_sha256"]!=RUNNER_SHA or m["checkpoint_revision"]!=runner.REV or m["checkpoint_weight_sha256"]!=runner.WEIGHT_SHA:fail("runner/model mismatch")
    if m["provider_calls"]!=0 or receipt["provider_calls"]!=0 or receipt["scope"]!=m["scope"]:fail("scope mismatch")
    items=index(receipt["terminal_records"])
    if set(items)!=set(images) or len(images)!=receipt["registered"] or len(m["registered_ids"])!=len(images) or set(m["registered_ids"])!=set(images):fail("incomplete run")
    records={}
    for i,t in items.items():
        r=read(folder/(i+".terminal.json"),t["sha256"])
        im=images[i]
        if r["id"]!=i or r["run_manifest_sha256"]!=receipt["run_manifest_sha256"] or r["image_sha256"]!=im["sha256"] or r["dimensions"]!=im["dimensions"] or r["state"]!=t["state"]:fail("terminal identity mismatch")
        if r["state"] not in ("SUCCEEDED","FAILED"):fail("bad terminal state")
        records[i]=r
    if sum(r["state"]=="SUCCEEDED" for r in records.values())!=receipt["succeeded"]:fail("success count mismatch")
    return m,records

def join(images,terms,refs):
    if not set(images)==set(terms)==set(refs):fail("incomplete paired inventory")
    rows=[]
    for i in sorted(images):
        im,t,r=images[i],terms[i],refs[i]
        if set(r)!={"id","image_sha256","dimensions","area_px","count"}:fail("bad reference schema")
        if r["image_sha256"]!=im["sha256"] or t["image_sha256"]!=im["sha256"] or r["dimensions"]!=im["dimensions"] or t["dimensions"]!=im["dimensions"]:fail("reference/prediction binding mismatch")
        w,h=im["dimensions"];pixels=w*h
        if type(r["area_px"])!=int or not 0<r["area_px"]<=pixels or type(r["count"])!=int or r["count"]<1 or r["count"]>r["area_px"]:fail("reference outside physical pixel/count bounds")
        if t["state"]=="SUCCEEDED":
            a,c,x=t["area_px"],t["count"],t["xor_area_px"]
            if type(a)!=int or type(c)!=int or type(x)!=int or not 0<=x<=a<=pixels or c<0:fail("prediction outside bounds")
            if not math.isclose(t["area_fraction"],a/pixels,rel_tol=1e-12,abs_tol=1e-12):fail("area fraction drift")
            if (a==0)!=(c==0):fail("empty mask/count inconsistency")
            cells={"area":{"state":"OK","value":a},"count":{"state":"OK","value":c}}
        elif t["state"]=="FAILED":
            cells={k:{"state":"FAILED","value":None} for k in ("area","count")}
        else:fail("unrecognised terminal")
        rows.append({"id":i,"reference":{"area":r["area_px"],"count":r["count"]},**cells})
    return rows

def summarize(images,rows,a,c,bootstrap=False):
    out=diag.score(rows,list(images),a,c)
    g=defaultdict(lambda:defaultdict(list))
    for r in rows:
        im=images[r["id"]]
        aok=r["area"]["state"]=="OK";cok=r["count"]["state"]=="OK"
        av=aok and abs(r["area"]["value"]-r["reference"]["area"])<=a*r["reference"]["area"]
        cv=cok and abs(r["count"]["value"]-r["reference"]["count"])<=c
        # all-attempt denominators; missing both cannot masquerade as agreement.
        g[im["genotype"]][im["replicate"]].append([int(aok),int(cok),int(av),int(cv),int(aok and cok and av!=cv)])
    names=["area_coverage","count_coverage","area_correct_report_fraction","count_correct_report_fraction","discordance_all_attempts"]
    clusters=[np.asarray([np.mean(v,axis=0) for v in plants.values()]) for _,plants in sorted(g.items())]
    totals=np.array([v.sum(0) for v in clusters]);ns=np.array([len(v) for v in clusters])
    out["plant_equal_weight"]=dict(zip(names,(totals.sum(0)/ns.sum()).tolist()))
    out["genotype_equal_weight"]=dict(zip(names,(totals/ns[:,None]).mean(0).tolist()))
    out["plants"]=int(ns.sum());out["genotypes"]=len(ns)
    if bootstrap:
        if len(ns)<10:fail("too few clusters for requested descriptive bootstrap")
        rng=np.random.default_rng(20261130)
        ix=rng.integers(0,len(ns),size=(10000,len(ns)))
        v=totals[ix].sum(1)/ns[ix].sum(1)[:,None]
        out["descriptive_genotype_resampling"]={k:[float(x) for x in np.quantile(v[:,j],[.025,.975])] for j,k in enumerate(names)}
    return out

def selftest():
    im={i:{"id":i,"genotype":"g","replicate":i,"dimensions":[10,10],"sha256":"1"*64} for i in ("a","b","c")}
    refs={i:{"id":i,"image_sha256":"1"*64,"dimensions":[10,10],"area_px":50,"count":5} for i in im}
    def t(a,c):return {"state":"SUCCEEDED","image_sha256":"1"*64,"dimensions":[10,10],"area_px":a,"area_fraction":a/100,"count":c,"xor_area_px":a}
    terms={"a":t(55,8),"b":t(60,5),"c":{"state":"FAILED","image_sha256":"1"*64,"dimensions":[10,10]}}
    rows=join(im,terms,refs);r=summarize(im,rows,.1,2)
    assert r["discordant_reports"]==2 and r["paired_reports"]==2 and r["tasks"]["area"]["failed"]==1
    assert math.isclose(r["plant_equal_weight"]["discordance_all_attempts"],2/3)
    for broken in ({k:v for k,v in refs.items() if k!="a"},dict(refs,a=dict(refs["a"],image_sha256="2"*64)),dict(refs,a=dict(refs["a"],area_px=101))):
        try:join(im,terms,broken)
        except ValueError:pass
        else:raise AssertionError("bad reference accepted")
    try:join(im,dict(terms,a=dict(terms["a"],area_fraction=.99)),refs)
    except ValueError:pass
    else:raise AssertionError("corrupt prediction accepted")
    print("INDEPENDENT_SCORER_SELFTEST_PASS=true")

def emit(path,obj):
    payload=json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if path.exists():
        if path.read_text()!=payload:fail("existing scoring receipt differs")
    else:
        with path.open("x") as f:f.write(payload)
    print(json.dumps(obj,indent=2));print("RECEIPT_SHA256="+sha(path))

def smoke():
    selftest();runner.freeze()
    if sha(Path(runner.__file__))!=RUNNER_SHA:fail("qualified runner drift")
    m=read(runner.DEV/"manifest.json",runner.DEV_SHA)
    old=read(runner.DEV/"report.json",runner.REPORT_SHA)
    rc=read(SMOKE/"receipt.json",SMOKE_SHA)
    assert rc["scope"]=="EXPOSED_DEVELOPMENT_ENGINEERING_SMOKE" and rc["identity_replay_mismatches"]==[] and rc["succeeded"]==3
    ids={x["id"] for x in rc["terminal_records"]}
    assert ids=={"case_2","case_11","case_20"}
    images=index([{"id":"case_"+str(x["case"]),"genotype":x["genotype"],"replicate":x["replicate"],"dimensions":x["dimensions"],"sha256":x["sha256"]} for x in m["cases"] if "case_"+str(x["case"]) in ids])
    metrics={"case_"+str(x["case"]):x["models"]["arabidopsis_mask2former"]["metrics"] for x in old["rows"] if "case_"+str(x["case"]) in ids}
    refs={i:{"id":i,"image_sha256":images[i]["sha256"],"dimensions":images[i]["dimensions"],"area_px":v["reference_union_area_px"],"count":v["reference_instances"]} for i,v in metrics.items()}
    run,terms=load_terminals(SMOKE,SMOKE_SHA,images)
    assert run["scope"]=="EXPOSED_DEVELOPMENT_ENGINEERING_SMOKE"
    rows=join(images,terms,refs)
    for r in rows:
        v=metrics[r["id"]]
        assert math.isclose(abs(r["area"]["value"]-r["reference"]["area"])/r["reference"]["area"],v["projected_area_relative_error"],abs_tol=1e-12)
        assert abs(r["count"]["value"]-r["reference"]["count"])==v["count_absolute_error"]
    pre=read(ST/"phenoguard_prospective_preflight_v0.1.json",PREFLIGHT_SHA)
    ch=read(ST/"phenoguard_checkpoint_chronology_v0.1.json",CHRONOLOGY_SHA)
    assert pre["roles_assigned"] is False and ch["checkpoint_training_overlap_cleared"] is False
    # Planning sensitivity only: bounded plant-level proportion, independent
    # plants assumption. Not applicable as a guarantee under dependence.
    plans=[]
    for q in pre["quota_options_not_assignments"]:
        n=q["hypothetical_evaluation_plants"]
        plans.append({"calibration":q["hypothetical_calibration_plants"],"evaluation":n,
                      "independent_plant_worst_case_hoeffding_95_halfwidth":math.sqrt(math.log(40)/(2*n)),
                      "independent_cluster_21_worst_case_hoeffding_95_halfwidth":math.sqrt(math.log(40)/(2*21))})
    emit(ST/"phenoguard_independent_scorer_smoke_v0.1.json",{"scope":"EXPOSED_ENGINEERING_SCORING_SMOKE_ONLY","runner_receipt_sha256":SMOKE_SHA,
        "script_sha256":sha(Path(__file__)),"historical_error_replay_pass":True,
        "descriptive_unapproved_tolerances":{"area_relative":.1,"count_absolute":2},
        "smoke_summary":summarize(images,rows,.1,2),
        "planning_sensitivity_not_power":plans,
        "no_new_inference":True,"no_prospective_access":True,"provider_calls":0,
        "limitations":["Three exposed smoke cases are engineering checks, not evidence of performance.",
         "Hoeffding calculation assumes independent units and equal weights; cluster value is illustrative, not a bound for the actual unequal design.",
         "No masks retained by identity runner, so this scorer cannot independently compute IoU.",
         "No scientific tolerances, split or prospective release approved."]})
    print("PHENOGUARD_INDEPENDENT_SCORER_SMOKE_PASS=true")

def prospective(a):
    # Separately attested scoring release binds all inputs and scorer bytes.
    # Local JSON is an integrity attestation, not reviewer authentication.
    sr=read(a.scoring_release,a.scoring_release_sha)
    if sr.get("schema")!="phenoguard-human-scoring-release-v0.1" or sr.get("approved") is not True:fail("scoring release missing")
    if sr.get("role")!=a.role or sr.get("scorer_sha256")!=sha(Path(__file__)) or sr.get("inference_release_sha256")!=a.release_sha or sr.get("prediction_receipt_sha256")!=a.receipt_sha:fail("scoring release binding mismatch")
    for k in ("custodian","domain_reviewer","approved_at"):
        if not isinstance(sr.get(k),str) or not sr[k].strip():fail("missing attestation")
    images,_,meta=runner.load_prospective(a);images=index(images)
    run,terms=load_terminals(a.run,a.receipt_sha,images)
    if any(run.get(k)!=v for k,v in meta.items()):fail("inference approval/role mismatch")
    if a.role=="evaluation" and sr.get("frozen_calibration_policy_sha256")!=sha(a.policy):fail("scoring policy binding drift")
    ref=read(a.references,sr["reference_manifest_sha256"])
    if ref.get("schema")!="phenoguard-scalar-reference-v0.1" or ref.get("role")!=a.role or ref.get("image_manifest_sha256")!=meta["image_manifest_sha256"] or ref.get("split_sha256")!=meta["split_sha256"]:fail("reference provenance mismatch")
    thresholds=read(a.thresholds,sr["thresholds_sha256"])
    if thresholds.get("schema")!="phenoguard-approved-measurement-tolerances-v0.1" or thresholds.get("protocol_sha256")!=meta["protocol_sha256"]:fail("threshold protocol mismatch")
    if type(thresholds["area_relative"]) not in (int,float) or type(thresholds["count_absolute"])!=int:fail("invalid tolerance types")
    rows=join(images,terms,index(ref["rows"]))
    result=summarize(images,rows,thresholds["area_relative"],thresholds["count_absolute"],bootstrap=True)
    emit(a.score_out,{"scope":"APPROVED_PROSPECTIVE_SCALAR_SCORING","role":a.role,
         "scoring_release_sha256":a.scoring_release_sha,"prediction_receipt_sha256":a.receipt_sha,
         "reference_manifest_sha256":sr["reference_manifest_sha256"],"thresholds_sha256":sr["thresholds_sha256"],
         "summary":result,"provider_calls":0})
if __name__=="__main__":
    os.umask(0o077)
    if not __debug__:fail("assertions required")
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="mode",required=True)
    sub.add_parser("smoke")
    a=sub.add_parser("score");a.add_argument("--role",choices=("calibration","evaluation"),required=True)
    for k in ("release","protocol","split","manifest","run","references","thresholds","scoring-release","score-out"):a.add_argument("--"+k,type=Path,required=True)
    for k in ("release-sha","receipt-sha","scoring-release-sha"):a.add_argument("--"+k,required=True)
    a.add_argument("--policy",type=Path)
    args=p.parse_args()
    if args.mode=="smoke":smoke()
    else:prospective(args)
