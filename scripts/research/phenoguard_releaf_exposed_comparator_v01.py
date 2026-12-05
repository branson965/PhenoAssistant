"""Internal AI-assisted fixed-comparator experiment on 189 previously exposed
PhenoLeaf-TS frames. No candidate archive access, training, threshold tuning,
agent calls, or independent generalisation claim.
Three stages: prepare image-only inventory, infer once, score frozen results.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import sys
import time
import hashlib
import subprocess
from collections import defaultdict
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_releaf_smoke_v01 as q
from scripts.research import verify_phenoguard_method_freeze as freeze
ST=ROOT/"data/_staging"
DEV=ST/"phenoleaf_ts_reciprocal_v0.1"
OUT=ST/"phenoguard_releaf_exposed_comparator_v0.1"
MANIFEST_SHA="b3461d3eb709987adac3e3126d6f5fc8970dcba50c3d0808bc02c45023fb4d93"
REPORT_SHA="9be2b13316325f0959db50e5361b0d06ad39fd2469101615006c4a87ca78be5d"
EXPOSURE_SHA="177db3cba1126dd7025af210a0c6d21f1117afc44ae795f80292c3ec17bd527a"
SMOKE_SHA="7b0464d1b9b54d589cc79a323a70f5cdfff150300c6b7cf473c250a29cdd7073"
LICENSE_SHA="16bc70a60ffe68cb657ef85f2edde966bae510a8c1634b6edced8785a82a43f2"
sha=q.sha
write=q.write
def read(p,h):
    if sha(p)!=h:raise ValueError("source drift: "+str(p))
    return json.loads(p.read_text())
def guard():
    if freeze.verify_manifest()!=(22,"25a6865458f29d5a91000de0cbca3dea8c1773cca8701af5f50f155205a6a294"):
        raise ValueError("freeze drift")
    if sha(ST/"phenoleaf_ts_source_v0.1/LICENSE.md")!=LICENSE_SHA:raise ValueError("dataset terms drift")
def inventory():
    m=read(DEV/"manifest.json",MANIFEST_SHA)
    e=read(ST/"phenoguard_exposure_exclusion_receipt_v0.1.json",EXPOSURE_SHA)
    assert not e["test_split_assigned"] and not e["checkpoint_training_overlap_cleared"]
    rows=[{k:c[k] for k in ("case","genotype","replicate","time_bin","file_name","sha256","dimensions")} for c in sorted(m["cases"],key=lambda c:c["case"])]
    groups={(c["genotype"],c["replicate"]) for c in rows}
    assert groups=={tuple(g) for g in e["development_groups"]}
    assert len(rows)==189 and len(groups)==63 and len({c["sha256"] for c in rows})==189
    assert not groups&{tuple(g) for g in e["candidate_groups"]}
    assert len({(c["genotype"],c["replicate"],c["time_bin"]) for c in rows})==189
    assert all(c["time_bin"] in ("early","middle","late") for c in rows)
    for c in rows:
        p=(ROOT/c["file_name"]).resolve(strict=True)
        if not p.is_relative_to((DEV/"images").resolve()) or sha(p)!=c["sha256"]:raise ValueError("not original exposed image")
    return rows
def prepare():
    guard();rows=inventory()
    s=read(q.OUT/"receipt.json",SMOKE_SHA)
    assert s["scope"]=="SYNTHETIC_ENGINEERING_ONLY" and s["succeeded"]==3
    obj={"scope":"EXPOSED_FIXED_MODEL_COMPARATOR_ONLY","source_manifest_sha256":MANIFEST_SHA,
         "exposure_sha256":EXPOSURE_SHA,"smoke_sha256":SMOKE_SHA,"script_sha256":sha(Path(__file__)),
         "rows":rows,"registered":189,"candidate_access":False,"tuning":False}
    OUT.mkdir(mode=0o700,exist_ok=True)
    p=OUT/"image_inventory.json"
    if p.exists():
        if json.loads(p.read_text())!=obj:raise ValueError("existing plan differs")
    else:write(p,obj)
    print("PLAN_SHA256="+sha(p))
    print("EXPOSED_COMPARATOR_PLAN_PASS=true")
def infer(plan_sha):
    import torch,ultralytics
    from ultralytics import YOLO,settings
    from PIL import Image
    guard()
    p=read(OUT/"image_inventory.json",plan_sha)
    if p["scope"]!="EXPOSED_FIXED_MODEL_COMPARATOR_ONLY" or p["script_sha256"]!=sha(Path(__file__)) or p["registered"]!=189 or p["source_manifest_sha256"]!=MANIFEST_SHA or p["exposure_sha256"]!=EXPOSURE_SHA:raise ValueError("plan mismatch")
    # Check the exact exposure-only allowlist, not outcome data.
    assert p["rows"]==inventory()
    s=read(q.OUT/"receipt.json",SMOKE_SHA)
    if not os.environ.get("SLURM_JOB_ID") or not torch.cuda.is_available() or os.environ.get("YOLO_OFFLINE")!="true" or os.environ.get("HF_HUB_OFFLINE")!="1" or any(os.environ.get(k) for k in ("OPENROUTER_API_KEY","OPENAI_API_KEY","HF_TOKEN","WANDB_API_KEY")):raise ValueError("execution guard")
    if sha(q.WEIGHTS)!=q.WEIGHT_SHA or ultralytics.__version__!=s["ultralytics"] or torch.__version__!=s["torch"]:raise ValueError("runtime drift")
    pkg=subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True).encode()
    if hashlib.sha256(pkg).hexdigest()!=s["package_freeze_sha256"]:raise ValueError("environment drift")
    cfg=s["config"];assert cfg=={"imgsz":768,"conf":.3,"iou":.7,"retina_masks":True,"device":0,"verbose":False,"save":False,"half":False}
    dest=OUT/"inference"
    if dest.exists():raise FileExistsError(dest)
    settings.update({"sync":False})
    model=YOLO(str(q.WEIGHTS),task="segment")
    if model.task!="segment":raise ValueError("model task mismatch")
    dest.mkdir(mode=0o700)
    terminals=[]
    for c in p["rows"]:
        w,h=c["dimensions"];start=time.monotonic()
        row={"case":c["case"],"image_sha256":c["sha256"],"state":"FAILED"}
        try:
            path=(ROOT/c["file_name"]).resolve(strict=True)
            if sha(path)!=c["sha256"]:raise ValueError("image drift")
            with Image.open(path) as im:
                if im.mode!="RGB" or im.size!=(w,h) or im.getexif().get(274,1)!=1:raise ValueError("image geometry drift")
                # Ultralytics ndarray convention is BGR, not RGB.
                a=np.asarray(im)[:,:,::-1].copy()
            torch.cuda.synchronize()
            rr=model.predict(source=a,**cfg);torch.cuda.synchronize()
            if len(rr)!=1 or tuple(rr[0].orig_shape)!=(h,w):raise ValueError("prediction geometry")
            r=rr[0]
            if r.boxes is None or len(r.boxes)==0:
                if r.masks is not None and len(r.masks):raise ValueError("orphan masks")
                masks=np.empty((0,h,w),np.uint8);scores=[]
            else:
                if r.masks is None or not (r.boxes.cls.detach().cpu().numpy()==0).all():raise ValueError("invalid output")
                masks=r.masks.data.detach().cpu().numpy();scores=r.boxes.conf.detach().cpu().numpy()
            row.update(q.metrics(masks,scores,h,w));row["state"]="SUCCEEDED"
        except Exception as exc:
            row.update(failure_type=type(exc).__name__,failure_message=str(exc)[:300])
        row["elapsed_seconds"]=time.monotonic()-start
        f=dest/("case_%03d.json"%c["case"]);write(f,row)
        terminals.append({"case":c["case"],"sha256":sha(f),"state":row["state"]})
        print(json.dumps(row,sort_keys=True),flush=True)
    receipt={"scope":p["scope"],"plan_sha256":plan_sha,"script_sha256":sha(Path(__file__)),
        "checkpoint_sha256":q.WEIGHT_SHA,"job_id":os.environ["SLURM_JOB_ID"],"gpu":torch.cuda.get_device_name(0),
        "terminals":terminals,"registered":189,"succeeded":sum(t["state"]=="SUCCEEDED" for t in terminals),
        "provider_calls":0,"candidate_access":False}
    write(dest/"receipt.json",receipt)
    print("INFERENCE_RECEIPT_SHA256="+sha(dest/"receipt.json"))
    print("RELEAF_EXPOSED_INFERENCE_COMPLETE=true")
def score(plan_sha,receipt_sha):
    guard()
    p=read(OUT/"image_inventory.json",plan_sha)
    assert p["rows"]==inventory() and p["script_sha256"]==sha(Path(__file__))
    rr=read(OUT/"inference/receipt.json",receipt_sha)
    assert rr["plan_sha256"]==plan_sha and rr["script_sha256"]==sha(Path(__file__)) and rr["checkpoint_sha256"]==q.WEIGHT_SHA and rr["registered"]==189 and rr["provider_calls"]==0
    old=read(DEV/"report.json",REPORT_SHA)
    by={r["case"]:r["models"]["arabidopsis_mask2former"]["metrics"] for r in old["rows"]}
    terms={t["case"]:t for t in rr["terminals"]}
    assert len(terms)==len(rr["terminals"])==189 and set(terms)==set(by)=={c["case"] for c in p["rows"]}
    rows=[]
    for c in p["rows"]:
        i=c["case"];t=terms[i]
        v=read(OUT/"inference"/("case_%03d.json"%i),t["sha256"])
        assert v["case"]==i and v["state"]==t["state"] and v["image_sha256"]==c["sha256"]
        m=by[i];ref_a=m["reference_union_area_px"];ref_c=m["reference_instances"]
        assert ref_a>0 and ref_c>=0 and m["structurally_accepted"]
        def errors(a,b):return [abs(a-ref_a)/ref_a,abs(b-ref_c)]
        specialist=errors(m["projected_union_area_px"],m["predicted_instances"])
        assert math.isclose(specialist[0],m["projected_area_relative_error"],abs_tol=1e-12) and specialist[1]==m["count_absolute_error"]
        generalist=errors(v["area_px"],v["count"]) if v["state"]=="SUCCEEDED" else None
        rows.append({"case":i,"genotype":c["genotype"],"replicate":c["replicate"],"time_bin":c["time_bin"],"specialist":specialist,"generalist":generalist})
    assert sum(r["generalist"] is not None for r in rows)==rr["succeeded"]
    def summary(rs):
        out={"attempted":len(rs)}
        for k in ("specialist","generalist"):
            x=np.asarray([r[k] for r in rs if r[k] is not None],float)
            out[k]={"reported":len(x),"coverage":len(x)/len(rs),
               "mean_errors":x.mean(0).tolist() if len(x) else None,
               "correct_report_fractions_all_attempts":(np.sum(x<=np.array([.1,2.]),axis=0)/len(rs)).tolist() if len(x) else [0.,0.],
               "discordant_all_attempts":int(np.sum((x[:,0]<=.1)!=(x[:,1]<=2))) if len(x) else 0}
        paired=[r for r in rs if r["generalist"] is not None]
        out["paired_success_only"]=len(paired)
        if paired:
            a=np.asarray([r["specialist"] for r in paired]);b=np.asarray([r["generalist"] for r in paired])
            out["paired_mean_error_delta_generalist_minus_specialist"]=(b-a).mean(0).tolist()
            out["generalist_lower_error"]=np.sum(b<a,axis=0).tolist()
            out["specialist_lower_error"]=np.sum(a<b,axis=0).tolist()
            out["ties"]=np.sum(a==b,axis=0).tolist()
            out["different_model_strictly_best_by_quantity"]=int(np.sum(((a[:,0]<b[:,0])&(a[:,1]>b[:,1]))|((a[:,0]>b[:,0])&(a[:,1]<b[:,1]))))
        return out
    # Paired correct-report fractions include failures as incorrect, aggregated
    # over frames within plant, then resampled by whole observed genotype.
    g=defaultdict(lambda:defaultdict(list))
    tol=np.array([.1,2.])
    for r in rows:
        a=(np.array(r["specialist"])<=tol).astype(float)
        b=(np.array(r["generalist"])<=tol).astype(float) if r["generalist"] is not None else np.zeros(2)
        g[r["genotype"]][r["replicate"]].append(b-a)
    groups=[np.array([np.mean(v,axis=0) for v in ps.values()]) for _,ps in sorted(g.items())]
    sums=np.array([x.sum(0) for x in groups]);ns=np.array([len(x) for x in groups])
    assert len(ns)==21 and ns.sum()==63
    rng=np.random.default_rng(20261130);idx=rng.integers(0,len(ns),size=(10000,len(ns)))
    draws=sums[idx].sum(1)/ns[idx].sum(1)[:,None]
    obj={"scope":"EXPOSED_FIXED_COMPARATOR_NOT_INDEPENDENT_VALIDATION","plan_sha256":plan_sha,"inference_receipt_sha256":receipt_sha,
        "script_sha256":sha(Path(__file__)),"historical_report_sha256":REPORT_SHA,"thresholds_exploratory":[.1,2],
        "metric_order":["relative_projected_pixel_area_error","absolute_visible_instance_count_error"],
        "overall":summary(rows),"by_time_bin":{k:summary([r for r in rows if r["time_bin"]==k]) for k in ("early","middle","late")},
        "plant_equal_correct_report_delta":(sums.sum(0)/ns.sum()).tolist(),
        "descriptive_genotype_cluster_bootstrap_95":np.quantile(draws,[.025,.975],axis=0).T.tolist(),
        "rows":rows,"candidate_access":False,"provider_calls":0,
        "limitations":["All specimens previously exposed; no independent validation or checkpoint overlap clearance.",
          "Fixed released ReLeaf configuration, not a tuned benchmark. No mask IoU, agent efficacy or latency comparison claimed.",
          "Paired continuous errors exclude generalist failures; correct-report fractions include every attempt.",
          "Thresholds descriptive only; bootstrap over observed genotype clusters, not confirmatory inference."]}
    f=OUT/"score.json";write(f,obj)
    print(json.dumps({k:v for k,v in obj.items() if k!="rows"},indent=2))
    print("SCORE_SHA256="+sha(f));print("RELEAF_EXPOSED_COMPARATOR_PASS=true")
if __name__=="__main__":
    os.umask(0o077)
    if not __debug__:raise RuntimeError("assertions required")
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","infer","score"));p.add_argument("--plan-sha");p.add_argument("--receipt-sha")
    a=p.parse_args()
    if a.mode=="prepare":prepare()
    elif a.mode=="infer":infer(a.plan_sha)
    else:score(a.plan_sha,a.receipt_sha)
