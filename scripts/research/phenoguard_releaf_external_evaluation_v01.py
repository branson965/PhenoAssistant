"""Prospective published-annotation benchmark. Internal AI-assisted code.
Prepare is metadata only. Infer and score require an explicit human release
bound to the exact plan. Local release is an attestation, not authentication
or proof of checkpoint/biological independence. No refitting.
"""
from __future__ import annotations
import argparse, hashlib, io, json, os, subprocess, sys, tempfile, time
from pathlib import Path
from zipfile import ZipFile
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_releaf_calibration_benchmark_v01 as cal
from scripts.research import phenoguard_releaf_prospective_policy_v01 as pol
POLICY_SHA="bd4c2023bb1158267f2867330765cf0f84a5a56080d28a1d4b76fde42af43089"
PROPOSAL_SHA="7d33724e99d74bc2b068e5b84a1cbae637dd62ec4e2f779a1bd36ea547af755c"
POL_CODE_SHA="f13b426ef37206fbaacb8c4df9b66fe6c82fe299fb8f081b0f81d3ea0ca13413"
OUT=cal.ST/"releaf_external_evaluation_v0.1"
need=cal.need
sha=cal.sha
read=cal.read
write=cal.write
N=245
NAMES=("unconditional","mean_confidence","min_confidence","shared_ridge","task_ridge")
def sources():
    need(sha(Path(cal.__file__))==pol.CAL_SHA and sha(Path(pol.__file__))==POL_CODE_SHA,"code drift")
    cal.guard()
    policy=read(pol.OUT/"frozen_candidate_policy.json",POLICY_SHA)
    prop=read(pol.OUT/"proposed_evaluation_plan.json",PROPOSAL_SHA)
    need(prop["policy_sha256"]==POLICY_SHA and policy["split_sha256"]==cal.SPLIT_SHA and policy["features"]==cal.FEATURES,"policy drift")
    split=read(cal.BASE/"provisional_split_PRIVATE.json",cal.SPLIT_SHA)
    ev=sorted((r for r in split["rows"] if r["proposed_role"]=="evaluation"),key=lambda r:r["stem"])
    need(len(ev)==N and len({r["group"] for r in ev})==113 and len({r["species"] for r in ev})==23 and not any(r["reference_audit"] for r in ev),"evaluation inventory")
    return policy,ev
def make_plan():
    _,ev=sources()
    rows=[{"id":"E%03d"%(i+1),"stem":r["stem"]} for i,r in enumerate(ev)]
    p={"scope":"PUBLISHED_ANNOTATION_AGREEMENT_ONLY","policy_sha256":POLICY_SHA,"proposal_sha256":PROPOSAL_SHA,
       "script_sha256":sha(Path(__file__)),"archive_sha256":cal.ARCH_SHA,"split_sha256":cal.SPLIT_SHA,
       "registered":N,"rows":rows,"release_required":True}
    OUT.mkdir(mode=0o700,exist_ok=True)
    f=OUT/"plan_PRIVATE.json"
    if f.exists():need(json.loads(f.read_text())==p,"plan drift")
    else:write(f,p)
    print("EVALUATION_PLAN_SHA256="+sha(f));print("EVALUATION_METADATA_PLAN_PASS=true")
def checked(h):
    policy,ev=sources();p=read(OUT/"plan_PRIVATE.json",h)
    need(p["script_sha256"]==sha(Path(__file__)) and p["policy_sha256"]==POLICY_SHA and p["proposal_sha256"]==PROPOSAL_SHA and p["archive_sha256"]==cal.ARCH_SHA and p["split_sha256"]==cal.SPLIT_SHA and p["registered"]==N and p["rows"]==[{"id":"E%03d"%(i+1),"stem":r["stem"]} for i,r in enumerate(ev)],"plan mismatch")
    return p,policy,ev
def release(h,path,digest):
    need(path is not None and digest is not None,"human release required")
    r=read(path,digest)
    need(r["scope"]=="AUTHOR_APPROVED_PUBLISHED_ANNOTATION_AGREEMENT_ONLY" and r["plan_sha256"]==h and r["policy_sha256"]==POLICY_SHA and r["proposal_sha256"]==PROPOSAL_SHA and r["split_sha256"]==cal.SPLIT_SHA,"release binding")
    need(r["approved"] is True and bool(r["author"].strip()) and bool(r["date"].strip()),"release approval")
    need(r["accepts_unresolved_checkpoint_provenance"] is True and r["accepts_unverified_biological_independence"] is True and r["accepts_no_independent_ground_truth_claim"] is True and r["accepts_blinded_review_separation"] is True,"limitations not accepted")
    return r
def decisions(policy,v):
    if v["state"]!="SUCCEEDED":return {k:[False,False] for k in NAMES}
    d=pol.decision_vectors(policy,cal.feature(v)[None,:])
    need(set(d)==set(NAMES),"policy inventory")
    return {k:d[k][0].tolist() for k in NAMES}
def infer(h,release_path,release_sha):
    import torch,ultralytics
    from ultralytics import YOLO,settings
    from PIL import Image
    p,policy,_=checked(h);release(h,release_path,release_sha)
    q=cal.q;s=read(q.OUT/"receipt.json",cal.SMOKE_SHA)
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available() and os.environ.get("YOLO_OFFLINE")=="true" and os.environ.get("HF_HUB_OFFLINE")=="1" and not any(os.environ.get(k) for k in ("OPENROUTER_API_KEY","OPENAI_API_KEY","HF_TOKEN","WANDB_API_KEY")),"execution guard")
    need(sha(q.WEIGHTS)==q.WEIGHT_SHA and ultralytics.__version__==s["ultralytics"] and torch.__version__==s["torch"],"runtime drift")
    need(hashlib.sha256(subprocess.check_output([sys.executable,"-m","pip","freeze"])).hexdigest()==s["package_freeze_sha256"],"package drift")
    cfg=s["config"];need(cfg=={"imgsz":768,"conf":.3,"iou":.7,"retina_masks":True,"device":0,"verbose":False,"save":False,"half":False},"configuration drift")
    dest=OUT/"inference";need(not dest.exists(),"preserve prior inference")
    settings.update({"sync":False});model=YOLO(str(q.WEIGHTS),task="segment");need(model.task=="segment","task")
    dest.mkdir(mode=0o700);terms=[]
    with ZipFile(cal.ARCH) as z:
        ims,_=cal.members(z)
        for c in p["rows"]:
            row={"id":c["id"],"state":"FAILED"};start=time.monotonic()
            try:
                raw=z.read(ims[c["stem"]]);row["image_sha256"]=hashlib.sha256(raw).hexdigest()
                with Image.open(io.BytesIO(raw)) as im:
                    need(im.getexif().get(274,1)==1,"orientation")
                    w,h0=im.size;row["dimensions"]=[w,h0];a=np.asarray(im.convert("RGB"))[:,:,::-1].copy()
                torch.cuda.synchronize();rr=model.predict(source=a,**cfg);torch.cuda.synchronize()
                need(len(rr)==1 and tuple(rr[0].orig_shape)==(h0,w),"geometry")
                r=rr[0]
                if r.boxes is None or len(r.boxes)==0:
                    need(r.masks is None or not len(r.masks),"orphan masks")
                    masks=np.empty((0,h0,w),np.uint8);scores=[]
                else:
                    need(r.masks is not None and (r.boxes.cls.detach().cpu().numpy()==0).all(),"invalid masks")
                    masks=r.masks.data.detach().cpu().numpy();scores=r.boxes.conf.detach().cpu().numpy()
                row.update(q.metrics(masks,scores,h0,w));row["state"]="SUCCEEDED"
                row["decisions"]=decisions(policy,row)
            except Exception as e:
                row.update(state="FAILED",failure_type=type(e).__name__,failure_message=str(e)[:300])
                row["decisions"]=decisions(policy,row)
            row["elapsed_seconds"]=time.monotonic()-start
            f=dest/(c["id"]+".json");write(f,row)
            terms.append({"id":c["id"],"state":row["state"],"sha256":sha(f)})
    rec={"scope":p["scope"],"plan_sha256":h,"release_sha256":release_sha,"policy_sha256":POLICY_SHA,
         "script_sha256":sha(Path(__file__)),"checkpoint_sha256":q.WEIGHT_SHA,"registered":N,
         "succeeded":sum(t["state"]=="SUCCEEDED" for t in terms),"terminals":terms,"job_id":os.environ["SLURM_JOB_ID"],"reference_label_members_opened":0,"provider_calls":0}
    write(dest/"receipt.json",rec)
    print("EVALUATION_INFERENCE_SHA256="+sha(dest/"receipt.json"));print("EVALUATION_DECISIONS_SEALED=true")
def bootstrap(rows):
    g=defaultdict(list)
    for r in rows:
        if "errors" not in r:continue
        v=np.asarray(r["errors"])<=cal.TOL
        a=np.asarray(r["decisions"]["task_ridge"],bool);b=np.asarray(r["decisions"]["shared_ridge"],bool)
        g[r["group"]].append([float(v[0]!=v[1]),float((a!=v).mean()-(b!=v).mean())])
    if not g:return None
    arr=[np.array(v) for _,v in sorted(g.items())];n=np.array([len(x) for x in arr]);s=np.array([x.sum(0) for x in arr]);m=s/n[:,None]
    idx=np.random.default_rng(20261130).integers(0,len(n),(10000,len(n)))
    crop=s[idx].sum(1)/n[idx].sum(1)[:,None];session=m[idx].mean(1)
    return {"scoreable_sessions":len(n),"order":["discordance","task_minus_shared_symmetric_decision_error"],
            "crop_equal_point":(s.sum(0)/n.sum()).tolist(),"session_equal_point":m.mean(0).tolist(),
            "crop_equal_descriptive_95":np.quantile(crop,[.025,.975],axis=0).T.tolist(),
            "session_equal_descriptive_95":np.quantile(session,[.025,.975],axis=0).T.tolist()}
def summary(rows):
    valid=[r for r in rows if "errors" in r];e=np.array([r["errors"] for r in valid],float).reshape(-1,2)
    grid=[]
    for a in (.05,.1,.2):
        for c in (1,2,3):
            grid.append({"tolerances":[a,c],**pol.contingency(e<=np.array([a,c]))})
    d={}
    for k in NAMES:
        rr=[{"group":r["group"],"scoreable":"errors" in r,
             "correct":(np.array(r["errors"])<=cal.TOL).tolist() if "errors" in r else None,
             "report":r["decisions"][k]} for r in rows]
        d[k]=pol.summarize_decisions(rr)
    return {"registered":len(rows),"sessions":len({r["group"] for r in rows}),"species":len({r["species"] for r in rows}),
            "scoreable_pairs":len(valid),"inference_successes":sum(r["state"]=="SUCCEEDED" for r in rows),
            "reference_successes":sum(r["reference_state"]=="SUCCEEDED" for r in rows),
            "mean_errors_scoreable":e.mean(0).tolist() if len(e) else None,"sensitivity":grid,"policies":d,"paired_bootstrap":bootstrap(rows)}
def score(h,rh,release_path,release_sha):
    from PIL import Image
    from scripts.research import phenoguard_releaf_reference_agreement_v01 as ref
    need(sha(Path(ref.__file__))==cal.SCORER_SHA,"reference code drift")
    p,policy,ev=checked(h);release(h,release_path,release_sha)
    rr=read(OUT/"inference/receipt.json",rh)
    need(rr["plan_sha256"]==h and rr["release_sha256"]==release_sha and rr["policy_sha256"]==POLICY_SHA and rr["script_sha256"]==sha(Path(__file__)) and rr["checkpoint_sha256"]==cal.q.WEIGHT_SHA and rr["registered"]==N and rr["reference_label_members_opened"]==0,"receipt drift")
    terms={t["id"]:t for t in rr["terminals"]}
    need(len(terms)==len(rr["terminals"])==N and set(terms)=={r["id"] for r in p["rows"]},"terminal inventory")
    by={r["stem"]:r for r in ev};rows=[]
    with ZipFile(cal.ARCH) as z,tempfile.TemporaryDirectory() as td:
        ims,labs=cal.members(z)
        for c in p["rows"]:
            t=terms[c["id"]];v=read(OUT/"inference"/(c["id"]+".json"),t["sha256"])
            need(v["id"]==c["id"] and v["state"]==t["state"] and v["decisions"]==decisions(policy,v),"terminal decision drift")
            b=by[c["stem"]];r={"id":c["id"],"group":b["group"],"species":b["species"],"state":v["state"],"decisions":v["decisions"],"reference_state":"FAILED"}
            try:
                raw=z.read(ims[c["stem"]])
                with Image.open(io.BytesIO(raw)) as im:
                    need(im.getexif().get(274,1)==1,"orientation");w,h0=im.size
                f=Path(td)/"label.txt";f.write_bytes(z.read(labs[c["stem"]]))
                g=ref.published(f,h0,w,b["species"]);need(g["area"]>0,"zero reference area")
                r.update(reference_state="SUCCEEDED",reference_area=g["area"],reference_count=g["count"])
            except (ValueError,RuntimeError,TypeError,OSError) as e:r["reference_error"]=str(e)[:300]
            if r["reference_state"]=="SUCCEEDED" and v["state"]=="SUCCEEDED":
                need(v["dimensions"]==[w,h0] and v["image_sha256"]==hashlib.sha256(raw).hexdigest(),"image binding drift")
                r["errors"]=[abs(v["area_px"]-g["area"])/g["area"],abs(v["count"]-g["count"])]
            rows.append(r)
    need(sum(r["state"]=="SUCCEEDED" for r in rows)==rr["succeeded"],"success count")
    familiar=[r for r in rows if r["species"] not in (14,22,26)];new=[r for r in rows if r["species"] in (14,22,26)]
    need(len(familiar)==200 and len(new)==45,"subgroup inventory")
    result={"scope":"HELD_OUT_PUBLISHED_ANNOTATION_AGREEMENT_NOT_BIOLOGICAL_VALIDATION",
            "plan_sha256":h,"inference_sha256":rh,"release_sha256":release_sha,"policy_sha256":POLICY_SHA,
            "script_sha256":sha(Path(__file__)),"overall":summary(rows),"calibration_represented_species":summary(familiar),
            "evaluation_only_species":summary(new),"rows":rows,"checkpoint_independence_cleared":False,
            "biological_independence_verified":False,"independent_ground_truth":False,"provider_calls":0,
            "limitations":["Fixed calibration thresholds; realised coverage may differ.","Scoreable-pair decision loss excludes unknown correctness; all-attempt report coverage and reference failures also reported.","Bootstrap descriptive over observed sessions; no biological independence guarantee.","No agent efficacy or model novelty claim."]}
    write(OUT/"score.json",result);print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2))
    print("EVALUATION_SCORE_SHA256="+sha(OUT/"score.json"));print("PUBLISHED_REFERENCE_EVALUATION_COMPLETE=true")
def selftest():
    pol.selftest()
    rows=[{"id":"a","group":"g1","species":1,"state":"SUCCEEDED","reference_state":"SUCCEEDED","errors":[.05,3],
           "decisions":{k:([True,False] if k=="task_ridge" else [True,True]) for k in NAMES}},
          {"id":"b","group":"g2","species":2,"state":"FAILED","reference_state":"SUCCEEDED","decisions":{k:[False,False] for k in NAMES}}]
    s=summary(rows);need(s["scoreable_pairs"]==1 and s["registered"]==2 and s["policies"]["task_ridge"]["correct_reports"]==[1,0],"summary denominator")
    need(s["paired_bootstrap"]["crop_equal_point"]==[1.,-.5],"paired contrast")
    try:release("x",None,None)
    except ValueError:pass
    else:raise AssertionError("missing release accepted")
    print("EXTERNAL_EVALUATION_SELFTEST_PASS=true")
if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","prepare","infer","score"))
    p.add_argument("--plan-sha");p.add_argument("--receipt-sha");p.add_argument("--release",type=Path);p.add_argument("--release-sha")
    a=p.parse_args();selftest()
    if a.mode=="prepare":make_plan()
    elif a.mode=="infer":infer(a.plan_sha,a.release,a.release_sha)
    elif a.mode=="score":score(a.plan_sha,a.receipt_sha,a.release,a.release_sha)
