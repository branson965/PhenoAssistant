"""Internal AI-assisted evidence export from sealed, closed campaigns.
No image/label reads, downloads, inference, fitting, threshold selection or
release. Diagnostic mechanism analysis is post hoc, not a new hypothesis test.
Outputs aggregate tables and figures' underlying numbers; not manuscript prose.
"""
from pathlib import Path
import csv,hashlib,json,math,os
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/"data/_staging/external_source_metadata_v0.1"
OUT=BASE/"phenoguard_evidence_bundle_v0.1"
PINS={
 "releaf":("releaf_external_evaluation_v0.1/score.json","08ad7aa6c5f061c44bb13679056da60b3725d8ce930373f64b8c9188ae69627f"),
 "llm":("phenoguard_claim_verification_dev_v0.1/local_gemma_v0.2/score.json","082b40a6333b25dbc1939ee3335f4a083b58d4950b4cd657694282faf6de4bf3"),
 "lexical":("phenoguard_claim_verification_dev_v0.1/template_baseline_v0.1.json","1554f6777fe5cd4e0f2b780718f9406d4d795b0a1bc60bd0658dd47e5638aa46"),
 "cost":("phenoguard_closed_evidence_v0.1/analysis.json","c779f804352cf5bf81ff03861ec6becbf52998fa1342a9eef547adb1e508ca02"),
 "canola_train":("canolatrack_train_feasibility_v0.1/receipt.json","326cceb23372a4d8e260979f378ae9555b82d704cee55432a0c1bbcc6d5b3461"),
 "canola_plan":("canolatrack_frozen_validation_v0.1/plan.json","e07e9797e6df65c9d3f7fed53306d1f667bd4a6543edaa1def2df1e4ccdf6571"),
 "canola_release":("canolatrack_frozen_validation_v0.1/evaluation/author_release.json","17fd2014882fa68067540bc0652f0e889dacc6dd95796340a743a0591dffa7fb"),
 "canola_predictions":("canolatrack_frozen_validation_v0.1/evaluation/predictions.json","2130f0822e92e170145d4e8333c50bb45873e3ebcf44cb5803f42acf3f660c69"),
 "canola_validation":("canolatrack_frozen_validation_v0.1/evaluation/score.json","ea9df8ff0da2b201f0b3c5eff3722b0fe0341b8be952ba6ff6203c44de3f9a09"),
}
QUANTITIES=("annotated_box_count","annotated_box_union_image_fraction")
def need(ok,m):
    if not ok:raise ValueError(m)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load():
    out={}
    for key,(rel,h) in PINS.items():
        p=BASE/rel
        need(sha(p)==h,"source drift: "+key)
        out[key]=json.loads(p.read_text())
    return out
def mechanism(e):
    need(e.ndim==2 and e.shape[1]==2 and len(e)>0 and np.isfinite(e).all(),"endpoint residual shape")
    # Exact per-pair identity:
    # |e0| + |e1| - |e1-e0| = 2 min(|e0|,|e1|) when e0,e1 have
    # the same nonzero sign; otherwise zero.
    both_nonzero=(e[:,0]!=0)&(e[:,1]!=0)
    same=both_nonzero&(np.sign(e[:,0])==np.sign(e[:,1]))
    opposite=both_nonzero&~same
    endpoint_sum=abs(e).sum(1)
    delta=abs(e[:,1]-e[:,0])
    cancellation=endpoint_sum-delta
    expected=2*np.minimum(abs(e[:,0]),abs(e[:,1]))*same
    need(np.allclose(cancellation,expected,atol=1e-12,rtol=1e-9),"cancellation identity")
    total=float(endpoint_sum.sum())
    return {"plants":len(e),"both_endpoints_exact":int((~(e!=0).any(1)).sum()),
            "one_nonzero_error":int(((e!=0).sum(1)==1).sum()),
            "same_sign_nonzero":int(same.sum()),"opposite_sign_nonzero":int(opposite.sum()),
            "mean_absolute_endpoint_error":float(abs(e).mean()),
            "mean_absolute_change_error":float(delta.mean()),
            "aggregate_cancellation_fraction":float(cancellation.sum()/total) if total else None,
            "mean_endpoint_error_signed":e.mean(0).tolist(),
            "endpoint_error_correlation":float(np.corrcoef(e.T)[0,1]) if (e.std(0)>0).all() else None}
def selftest():
    s=mechanism(np.array([[2.,2.],[-2.,2.],[0.,2.],[0.,0.]]))
    need(s["same_sign_nonzero"]==s["opposite_sign_nonzero"]==s["one_nonzero_error"]==s["both_endpoints_exact"]==1,"partition")
    need(abs(s["aggregate_cancellation_fraction"]-.4)<1e-12,"mechanism test")
    print("EVIDENCE_BUNDLE_SELFTEST_PASS=true")
def csvwrite(path,rows):
    need(len(rows)>0,"empty table")
    fields=list(rows[0]);need(all(set(r)==set(fields) for r in rows),"table schema")
    with path.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def main():
    os.umask(0o077);selftest()
    need(not OUT.exists(),"preserve existing evidence bundle")
    x=load();r=x["releaf"];l=x["llm"];lex=x["lexical"];c=x["cost"];v=x["canola_validation"];p=x["canola_plan"]
    need(r["scope"]=="HELD_OUT_PUBLISHED_ANNOTATION_AGREEMENT_NOT_BIOLOGICAL_VALIDATION" and not r["independent_ground_truth"],"ReLeaf scope")
    need(l["scope"]=="CONSTRUCTED_DEVELOPMENT_ONLY_NOT_AGENT_EFFICACY" and lex["exact_claims"]==128,"LLM scope")
    need(c["scope"]=="POST_HOC_CLOSED_EVIDENCE_DIAGNOSTIC_ONLY","cost scope")
    need(v["plan_sha256"]==PINS["canola_plan"][1] and v["release_sha256"]==PINS["canola_release"][1] and v["predictions_sha256"]==PINS["canola_predictions"][1] and v["primary_descriptive_gate_pass"] is False,"Canola bindings or gate")
    need(p["training_receipt_sha256"]==PINS["canola_train"][1] and p["primary"]==QUANTITIES[0] and p["validation_files_opened_during_prepare"]==0,"Canola plan")
    rows=v["rows"];pred=x["canola_predictions"]["rows"]
    by={z["plant"]:z for z in pred}
    need(len(rows)==len(pred)==len(by)==37 and all(z["state"]=="SCOREABLE" and z["prediction"]==by[z["plant"]]["prediction"] and z["frames"]==by[z["plant"]]["frames"] for z in rows),"Canola inventory or prediction drift")
    y=np.array([z["reference"] for z in rows]);a=np.array([z["prediction"] for z in rows])
    need(y.shape==a.shape==(37,2,2),"Canola array shape")
    err=a-y
    need(np.all(err[:,:,0]==np.round(err[:,:,0])),"noninteger count error")
    temporal=[];mechanisms={}
    train=x["canola_train"];tby={z["plant"]:z for z in train["rows"]}
    for j,q in enumerate(QUANTITIES):
        val=v["results"][q];dev=train["results"][q]
        m=mechanism(err[:,:,j]);mechanisms[q]={"official_validation_post_hoc":m}
        need(abs(m["mean_absolute_change_error"]-val["change_mae"])<1e-12 and abs(m["mean_absolute_endpoint_error"]-val["endpoint_mae"])<1e-12,"Canola MAE replay")
        for split in ("calibration","development_check"):
            rs=[tby[i] for i in train["split"][split] if tby[i]["state"]=="SCOREABLE"]
            e=np.array([z["prediction"] for z in rs])-np.array([z["reference"] for z in rs])
            mechanisms[q][split+"_post_hoc"]=mechanism(e[:,:,j])
        for split,n,reg,d,e,dw,ew in (
          ("train_development",dev["development_check_scoreable"],47,dev["direct_delta_empirical_coverage"],dev["endpoint_propagated_empirical_coverage"],dev["direct_delta_interval_width"],dev["endpoint_propagated_interval_width"]),
          ("official_validation",val["scoreable"],val["registered"],val["direct_coverage_scoreable"],val["endpoint_coverage_scoreable"],val["direct_width"],val["endpoint_width"])):
            temporal.append({"split":split,"quantity":q,"registered":reg,"scoreable":n,
                 "direct_covered":round(n*d),"propagated_covered":round(n*e),"direct_width":dw,"propagated_width":ew,
                 "direct_coverage_registered":round(n*d)/reg,"propagated_coverage_registered":round(n*e)/reg,
                 "width_reduction":1-dw/ew})
    rr=r["rows"];need(len(rr)==245 and all("errors" in z for z in rr),"ReLeaf rows")
    good=np.array([z["errors"] for z in rr])<=np.array([.1,2.])
    need(int((good[:,0]!=good[:,1]).sum())==94,"ReLeaf count")
    policy=[]
    for k,z in c["fixed_policy_counts"].items():
        for j,q in enumerate(("projected_union_pixel_area","visible_annotation_count")):
            policy.append({"policy":k,"quantity":q,"registered":245,
                "correct_reports":z["correct_reports"][j],"incorrect_reports":z["incorrect_reports"][j],
                "correct_withheld":z["correct_withheld"][j],"incorrect_withheld":z["incorrect_withheld"][j],
                "coverage":z["coverage"][j]})
    llm=[]
    for k in ("direct","extract_verify","typed_deterministic"):
        z=l["results"][k]["overall"]
        llm.append({"condition":k,"claims":z["claims"],"exact_claims":z["exact_claims"],"cases":z["cases"],
            "exact_cases":z["exact_cases"],"parseable_cases":z["parseable_cases"],"unsupported_reports_parseable":z["unsupported_reports_parseable_only"]})
    llm.append({"condition":"exposed_template_lexical","claims":lex["claims"],"exact_claims":lex["exact_claims"],"cases":lex["cases"],
            "exact_cases":lex["exact_cases"],"parseable_cases":None,"unsupported_reports_parseable":None})
    cost=[]
    for z in c["cost_grid"]:
        for k,val in z["fixed_policy_mean_loss"].items():
            cost.append({"area_weight":z["area_weight"],"wrong_report_to_wrong_withhold_cost":z["wrong_report_to_wrong_withhold_cost"],"policy":k,"normalized_loss":val})
    OUT.mkdir(mode=0o700)
    for name,data in (("releaf_fixed_policy_counts.csv",policy),("releaf_cost_grid.csv",cost),("local_llm_comparison.csv",llm),("canola_temporal_intervals.csv",temporal)):
        csvwrite(OUT/name,data)
    with (OUT/"canola_error_mechanism.json").open("x") as f:json.dump(mechanisms,f,indent=2,allow_nan=False);f.write("\n")
    files={z.name:sha(z) for z in sorted(OUT.iterdir())}
    receipt={"scope":"INTERNAL_CLOSED_EVIDENCE_EXPORT_POST_HOC","source_sha256":{k:h for k,(_,h) in PINS.items()},
        "script_sha256":sha(Path(__file__)),"files":files,"canola_primary_gate_pass":False,
        "novel_method_established":False,"native_agent_efficacy_established":False,"independent_biological_reference":False,
        "new_image_reads":0,"new_label_reads":0,"provider_calls":0,"gpu_calls":0}
    with (OUT/"receipt.json").open("x") as f:json.dump(receipt,f,indent=2);f.write("\n")
    print(json.dumps({"canola_mechanism":mechanisms,"receipt":receipt},indent=2))
    print("EVIDENCE_BUNDLE_SHA256="+sha(OUT/"receipt.json"))
    print("EVIDENCE_BUNDLE_COMPLETE=true")
if __name__=="__main__":main()
