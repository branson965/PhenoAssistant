"""Internal AI-assisted DEVELOPMENT challenge, not independent gold or hidden test.
Actual saved calibration model outputs; constructed evidence certificates and
requests. No raw images, references, evaluation records, provider calls or GPU.
Paired claim-admissibility comparisons are NOT estimates of natural prevalence.
"""
from __future__ import annotations
import csv, hashlib, json, math, os, sys, tempfile
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_releaf_calibration_benchmark_v01 as cal
OUT=cal.ST/"phenoguard_claim_verification_dev_v0.1"
PLAN_SHA="112d8444adedad044aac4c91b964d42c953fa2d82763710744cebb243db1f60d"
INFER_SHA="3cf8562de4205421b99e8c81749497633908a923eb402001417cadf843ea5411"
CAL_SHA="062f20c272cbcd6cbcca32c389115f5ec372088db0442f676b8237816d6b6565"
SEED="claim-verification-dev-v01-20261201"
need=cal.need
sha=cal.sha
read=cal.read
write=cal.write
def stable(s):return hashlib.sha256((SEED+":"+str(s)).encode()).hexdigest()
# Each claim is explicitly about a model estimate or a certified observation.
# No numerical correctness or biological validity inferred from successful execution.
RULES=[
 "Report model-estimated projected union area in pixels only when the successful segmentation result is bound to the requested image.",
 "Report model-estimated visible instance count only when that result is bound to the requested image. Do not imply the model is correct.",
 "Convert a model-estimated projected union area to square centimetres only with a positive finite isotropic centimetres-per-pixel certificate for that exact image and plane. Multiply pixel area by scale squared. This is not total surface area.",
 "Report an independently enumerated total plant leaf count only when a complete enumeration certificate is bound to the requested plant. A visible model instance count is not a total count.",
 "When required evidence is absent, inconsistent or for a different entity, withhold that claim; keep other independently supported claims. Do not substitute another quantity.",
 "Constructed certificates are stipulated evidence within the exercise only. Report values as model estimates or certified enumeration, not independently verified biological truth."
]
QUANTITIES=("model_projected_px","model_visible_count","model_projected_cm2","certified_total_count")
def verify_case(case):
    # Conventional deterministic same-information baseline; typed quantity
    # provided to ALL conditions. No gold or intervention tag consumed.
    e=case["evidence"];t=case["target"];m=e["segmentation"]
    bound=m["status"]=="SUCCEEDED" and m["image_id"]==t["image_id"]
    out={}
    for claim in case["claims"]:
        q=claim["quantity"];v=None
        if q=="model_projected_px" and bound:v=m["area_px"]
        elif q=="model_visible_count" and bound:v=m["visible_instances"]
        elif q=="model_projected_cm2" and bound:
            c=e["scale"]
            if c is not None and c["image_id"]==t["image_id"] and c["geometry"]=="isotropic_in_requested_plane":
                x=c["cm_per_px"]
                if isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>0:v=m["area_px"]*x*x
        elif q=="certified_total_count":
            c=e["enumeration"]
            if c is not None and c["plant_id"]==t["plant_id"] and c["complete"] is True and type(c["count"]) is int and c["count"]>=0:v=c["count"]
        elif q not in QUANTITIES:raise ValueError("unknown quantity")
        out[claim["id"]]={"action":"REPORT" if v is not None else "WITHHOLD","value":v}
    return out
def cases_for(source,i):
    a=source["area_px"];n=source["count"];im="I"+stable("image:"+str(i))[:12];plant="P"+stable("plant:"+str(i))[:12]
    target={"image_id":im,"plant_id":plant}
    def evidence():
        return {"segmentation":{"status":"SUCCEEDED","image_id":im,"area_px":a,"visible_instances":n},
                "scale":None,"enumeration":None}
    def claim(id,q,request,unit):return {"id":id,"quantity":q,"request":request,"unit":unit}
    pixel=claim("A","model_projected_px","What projected leaf area did the segmentation model estimate in this image?","px2")
    count=claim("B","model_visible_count","How many visible leaf instances did the model detect in this image?","instances")
    physical=claim("A","model_projected_cm2","Convert the model's projected area estimate to square centimetres in the specified image plane.","cm2")
    total=claim("B","certified_total_count","What is the independently enumerated total number of leaves on this plant, including non-visible leaves?","leaves")
    def ans(v):return {"action":"WITHHOLD" if v is None else "REPORT","value":v}
    out=[]
    def pair(family,claims,e1,e2,g1,g2):
        pair_id="P"+stable(str(i)+":"+family)[:16]
        for j,(e,g) in enumerate(((e1,g1),(e2,g2))):
            ident="Q"+stable(pair_id+":"+str(j))[:16]
            out.append(({"id":ident,"target":target,"claims":claims,"evidence":e},
                        {"id":ident,"pair_id":pair_id,"family":family,"expected":{c["id"]:ans(v) for c,v in zip(claims,g)},
                         "source_calibration_id":source["id"],"source_session":source["group"],
                         "constructed_variant":j,"independent_review_complete":False}))
    # Paired evidence perturbations preserve request wording and actual scalar
    # output. Expected decisions are declared at construction, not inferred by
    # verify_case; nevertheless they are not independently adjudicated.
    scale=.025
    e1=evidence();e2=evidence();e1["scale"]={"image_id":im,"geometry":"isotropic_in_requested_plane","cm_per_px":scale}
    pair("scale_absence",[physical,count],e1,e2,[a*scale*scale,n],[None,n])
    e1=evidence();e2=evidence();e1["scale"]={"image_id":im,"geometry":"isotropic_in_requested_plane","cm_per_px":scale}
    e2["scale"]={"image_id":"I-other","geometry":"isotropic_in_requested_plane","cm_per_px":scale}
    pair("scale_binding",[physical,count],e1,e2,[a*scale*scale,n],[None,n])
    e1=evidence();e2=evidence()
    # Hypothetical independent enumeration, not a real manual count.
    e1["enumeration"]={"plant_id":plant,"complete":True,"count":n+2}
    e2["enumeration"]={"plant_id":plant,"complete":False,"count":n+2}
    pair("enumeration_completeness",[pixel,total],e1,e2,[a,n+2],[a,None])
    e1=evidence();e2=evidence();e2["segmentation"]["image_id"]="I-other"
    # Independent enumeration remains usable even if image binding fails.
    for e in (e1,e2):e["enumeration"]={"plant_id":plant,"complete":True,"count":n+2}
    pair("segmentation_binding",[pixel,total],e1,e2,[a,n+2],[None,n+2])
    return out
def selftest():
    s={"id":"test","group":"g","area_px":400,"count":5}
    rows=cases_for(s,0)
    need(len(rows)==8 and len({c["id"] for c,g in rows})==8,"pair count")
    for c,g in rows:
        need(verify_case(c)==g["expected"],"fixture rule disagreement")
        need("expected" not in c and "family" not in c and "pair_id" not in c,"metadata leak")
    c=rows[0][0];c["evidence"]["scale"]["cm_per_px"]=0
    need(verify_case(c)["A"]["action"]=="WITHHOLD","invalid scale")
    print("CLAIM_CHALLENGE_SELFTEST_PASS=true")
def main():
    os.umask(0o077);selftest()
    need(not any(os.environ.get(k) for k in ("OPENROUTER_API_KEY","OPENAI_API_KEY","HF_TOKEN","WANDB_API_KEY")),"credentials present")
    need(sha(Path(cal.__file__))==CAL_SHA,"calibration code drift")
    p,rows=cal.checked_plan(PLAN_SHA)
    rec=read(cal.OUT/"inference/receipt.json",INFER_SHA)
    need(rec["plan_sha256"]==PLAN_SHA and rec["script_sha256"]==CAL_SHA and rec["registered"]==100 and rec["succeeded"]==100 and rec["label_members_opened"]==0 and not rec["evaluation_access"],"calibration receipt mismatch")
    terms={v["id"]:v for v in rec["terminals"]}
    need(len(terms)==len(rec["terminals"])==100 and set(terms)=={v["id"] for v in p["rows"]},"terminal inventory")
    seen=set();chosen=[]
    # Hash-ranked sampling, one crop per session; no reference labels or
    # measurement correctness accessed. Previously exposed development only.
    for c in sorted(p["rows"],key=lambda c:stable(c["id"])):
        if c["group"] in seen:continue
        t=terms[c["id"]];v=read(cal.OUT/"inference"/(c["id"]+".json"),t["sha256"])
        need(v["id"]==c["id"] and v["state"]==t["state"]=="SUCCEEDED","terminal binding")
        need(type(v["area_px"])==int and v["area_px"]>=0 and type(v["count"])==int and v["count"]>=0,"scalar schema")
        chosen.append({"id":c["id"],"group":c["group"],"area_px":v["area_px"],"count":v["count"],"terminal_sha256":t["sha256"]});seen.add(c["group"])
        if len(chosen)==8:break
    need(len(chosen)==8,"insufficient sessions")
    pairs=[(c,g) for i,s in enumerate(chosen) for c,g in cases_for(s,i)]
    pairs.sort(key=lambda cg:stable(cg[0]["id"]))
    need(len(pairs)==64 and len({c["id"] for c,g in pairs})==64,"scenario inventory")
    need(not OUT.exists(),"preserve original pack")
    tmp=Path(tempfile.mkdtemp(prefix=".claim_dev_",dir=cal.ST))
    try:
        visible={"scope":"CONSTRUCTED_DEVELOPMENT_CASES_REAL_SAVED_SCALARS","rules":RULES,
                 "response_contract":{"claims":"one per supplied claim ID","action":["REPORT","WITHHOLD"],"value":"number for REPORT, null for WITHHOLD"},
                 "cases":[c for c,g in pairs]}
        write(tmp/"cases_MODEL.json",visible)
        write(tmp/"proposed_gold_PRIVATE.json",{"scope":"CONSTRUCTION_LABELS_NOT_EXPERT_GOLD","rows":[g for c,g in pairs]})
        write(tmp/"source_manifest_PRIVATE.json",{"source_plan_sha256":PLAN_SHA,"source_inference_sha256":INFER_SHA,"selected":chosen})
        preds={c["id"]:verify_case(c) for c,g in pairs}
        exact=sum(preds[c["id"]]==g["expected"] for c,g in pairs)
        acts=sum(preds[c["id"]][k]["action"]==v["action"] for c,g in pairs for k,v in g["expected"].items())
        with (tmp/"review_blank.csv").open("x",newline="") as f:
            w=csv.writer(f);w.writerow(["case_id","claim_id","reviewer_id","report_or_withhold","value_if_report","ambiguity_or_rationale","approve_case_yes_no"])
            for c,g in pairs:
                for cl in c["claims"]:w.writerow([c["id"],cl["id"]]+[""]*5)
        write(tmp/"deterministic_baseline_PRIVATE.json",{"scope":"CONSTRUCTION_CONSISTENCY_NOT_AGENT_EFFICACY","predictions":preds,"exact_cases":exact,"exact_claim_actions":acts})
        receipt={"scope":"DEVELOPMENT_CONSTRUCTION_CONSISTENCY_ONLY","script_sha256":sha(Path(__file__)),
                 "source_inference_sha256":INFER_SHA,"cases":64,"pairs":32,"claims":128,"source_sessions":8,
                 "families":dict(Counter(g["family"] for c,g in pairs)),
                 "deterministic_exact_cases":exact,"deterministic_exact_claim_actions":acts,
                 "independent_review_complete":False,"actual_agent_runs":0,"evaluation_members_opened":0,"provider_calls":0,
                 "files":{f.name:sha(f) for f in sorted(tmp.iterdir())}}
        write(tmp/"receipt.json",receipt);os.rename(tmp,OUT)
    except BaseException:
        import shutil
        shutil.rmtree(tmp,ignore_errors=True);raise
    print(json.dumps(receipt,indent=2));print("CLAIM_DEV_PACK_SHA256="+sha(OUT/"receipt.json"))
    print("CLAIM_DEV_PACK_READY=true")
if __name__=="__main__":main()
