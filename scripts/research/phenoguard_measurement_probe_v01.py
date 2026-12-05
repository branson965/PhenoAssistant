"""Bounded development-only GPU probe feasibility, not a new method claim.
Only 63 already-exposed middle images, no new labels or agent trials.
Each shard uses the pinned original M2F checkpoint, batch size one and
original postprocessing threshold. No external provider.
"""
from __future__ import annotations
import argparse
import json
import os
import sys
import time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from scripts.research import phase8_potato_cross_capability_pilot as pilot
from scripts.research import phase8_saved_prediction_credibility as prev
OUT=prev.ST/"phenoguard_measurement_probe_v0.1"
MANIFEST=prev.SOURCES[2][4]
LONG_SHA="1e0a884935b0bfe7bf641b117e51cf1c12e889ec7748a6f5811d8f4e8bb2d28c"
PROBES=("identity","hflip","rot90","dark085","bright115")
SHARDS=7

def inputs():
    prev.checked(prev.ST/"phenoguard_longitudinal_correction_screen_v0.1.json",LONG_SHA)
    m=prev.checked(prev.ST/prev.SOURCES[2][1]/"manifest.json",MANIFEST)
    n,h=pilot.verify_manifest()
    if m["method_freeze"]!={"count":n,"sha256":h}:raise ValueError("freeze drift")
    if prev.sha(prev.ST/prev.SOURCES[2][1]/"report.json")!=prev.SOURCES[2][3]:raise ValueError("report drift")
    cases=sorted((c for c in m["cases"] if c["time_bin"]=="middle"),key=lambda c:(c["genotype"],c["replicate"]))
    if len(cases)!=63 or len({(c["genotype"],c["replicate"]) for c in cases})!=63:raise ValueError("plant inventory")
    return m,cases

def run(shard):
    import torch
    from PIL import Image,ImageEnhance
    from huggingface_hub import snapshot_download
    from transformers import AutoImageProcessor,Mask2FormerForUniversalSegmentation
    if not os.environ.get("SLURM_JOB_ID") or not torch.cuda.is_available():raise ValueError("GPU allocation required")
    if os.environ.get("OPENROUTER_API_KEY") or os.environ.get("HF_HUB_OFFLINE")!="1":raise ValueError("offline credentials guard")
    m,cases=inputs()
    snap=Path(snapshot_download(repo_id=pilot.ARA,revision=pilot.REV,local_files_only=True))
    files={p.relative_to(snap).as_posix():prev.sha(p) for p in sorted(snap.rglob("*")) if p.is_file()}
    if snap.name!=pilot.REV or files!=m["ara_snapshot_files"]:raise ValueError("checkpoint drift")
    OUT.mkdir(mode=0o700,parents=True,exist_ok=True)
    target=OUT/f"shard_{shard:02d}.json"
    if target.exists():raise FileExistsError(target)
    proc=AutoImageProcessor.from_pretrained(str(snap),local_files_only=True)
    proc.do_normalize=proc.do_resize=proc.do_rescale=True
    l2i=json.loads((snap/"label2id.json").read_text());i2l=json.loads((snap/"id2label.json").read_text())
    model=Mask2FormerForUniversalSegmentation.from_pretrained(str(snap),label2id=l2i,id2label=i2l,ignore_mismatched_sizes=False,local_files_only=True).to("cuda").eval()
    rows=[]
    for c in cases[shard*9:(shard+1)*9]:
        path=(ROOT/c["file_name"]).resolve(strict=True)
        if prev.sha(path)!=c["sha256"]:raise ValueError("image hash drift")
        with Image.open(path) as source: im=source.convert("RGB")
        if list(im.size)!=c["dimensions"]:raise ValueError("image dimensions drift")
        transforms=(im,im.transpose(Image.Transpose.FLIP_LEFT_RIGHT),im.transpose(Image.Transpose.ROTATE_90),
                    ImageEnhance.Brightness(im).enhance(.85),ImageEnhance.Brightness(im).enhance(1.15))
        anchor=None
        for name,img in zip(PROBES,transforms):
            start=time.monotonic()
            row={"case":c["case"],"image_sha256":c["sha256"],"probe":name,"state":"FAILED"}
            try:
                with torch.no_grad():
                    result=model(**proc(images=[img],return_tensors="pt").to("cuda"))
                    out=proc.post_process_instance_segmentation(result,threshold=.8,target_sizes=[img.size[::-1]],return_binary_maps=True)[0]
                info=out["segments_info"]
                if any(str(i2l[str(s["label_id"])]).casefold()!="leaf" for s in info):raise ValueError("non-leaf label")
                if info:
                    masks=out["segmentation"].detach().cpu().numpy().astype(bool)
                    if masks.shape!=(len(info),img.height,img.width) or not masks.reshape(len(info),-1).any(1).all():raise ValueError("invalid masks")
                    union=masks.any(0)
                else:union=np.zeros((img.height,img.width),bool)
                if name=="hflip":union=np.fliplr(union)
                if name=="rot90":union=np.rot90(union,-1)
                if union.shape!=(im.height,im.width):raise ValueError("inverse geometry")
                scores=[float(s["score"]) for s in info]
                if not all(np.isfinite(s) and 0<=s<=1 for s in scores):raise ValueError("invalid confidence")
                if name=="identity":anchor=union.copy()
                denom=int(np.logical_or(anchor,union).sum()) if anchor is not None else 0
                iou=float(np.logical_and(anchor,union).sum()/denom) if denom else (1. if anchor is not None else None)
                row.update(state="SUCCEEDED",area_px=int(union.sum()),area_fraction=float(union.mean()),count=len(info),
                    score_mean=float(np.mean(scores)) if scores else 0.,score_min=min(scores) if scores else 0.,
                    anchor_union_iou=iou)
            except Exception as exc:
                row.update(failure_type=type(exc).__name__,failure_message=str(exc)[:500])
            row["elapsed_seconds"]=time.monotonic()-start
            rows.append(row)
            print(json.dumps(row),flush=True)
    pilot.write(target,{"scope":"EXPOSED_DEVELOPMENT_PROBE_FEATURES_ONLY","script_sha256":prev.sha(Path(__file__)),
        "manifest_sha256":MANIFEST,"shard":shard,"checkpoint_revision":pilot.REV,"gpu":torch.cuda.get_device_name(0),
        "job_id":os.environ["SLURM_JOB_ID"],"rows":rows,"provider_calls":0})
    print("PROBE_SHARD_SHA256="+prev.sha(target))

def score():
    from scripts.research import ceva_development_allocation_v01 as d
    m,cases=inputs()
    reports={}
    for shard in range(SHARDS):
        p=OUT/f"shard_{shard:02d}.json";r=json.loads(p.read_text())
        if r["script_sha256"]!=prev.sha(Path(__file__)) or r["manifest_sha256"]!=MANIFEST or r["shard"]!=shard or r["checkpoint_revision"]!=pilot.REV:raise ValueError("shard drift")
        expected={(c["case"],c["sha256"],v) for c in cases[shard*9:(shard+1)*9] for v in PROBES}
        if len(r["rows"])!=len(expected) or {(z["case"],z["image_sha256"],z["probe"]) for z in r["rows"]}!=expected:raise ValueError("probe inventory drift")
        for z in r["rows"]:reports[z["case"],z["probe"]]=z
    old={r["case"]:r for r in prev.gather() if r["cohort"]=="arabidopsis" and r["applicable"] and r["time_bin"]=="middle"}
    failed=[z for z in reports.values() if z["state"]!="SUCCEEDED" or z.get("anchor_union_iou") is None]
    drift=[]
    for c in cases:
        z=reports[c["case"],"identity"];v=old[c["case"]]["metrics"]
        if z["state"]=="SUCCEEDED" and (z["count"]!=v["predicted_instances"] or z["area_px"]!=v["projected_union_area_px"]):
            drift.append(c["case"])
    receipt={"scope":"EXPOSED_DEVELOPMENT_ONLY","script_sha256":prev.sha(Path(__file__)),
        "manifest_sha256":MANIFEST,"shard_sha256":[prev.sha(OUT/f"shard_{s:02d}.json") for s in range(SHARDS)],
        "registered":len(reports),"failed":failed,"identity_drift_cases":drift,"provider_calls":0}
    if failed or drift:
        receipt["status"]="BLOCKED_INCOMPLETE_OR_IDENTITY_DRIFT"
        pilot.write(OUT/"score_blocked.json",receipt)
        print(json.dumps(receipt,indent=2));return
    f=[];y=[];x=[];gen=[];raw=[];generic=[];specific=[];full=[]
    for c in cases:
        r=old[c["case"]];v=r["metrics"];a=[reports[c["case"],p] for p in PROBES]
        z=np.array([[t["area_fraction"],t["count"]] for t in a])
        f.append(z[0]);raw.append(z);y.append([v["reference_union_area_px"]/np.prod(c["dimensions"]),v["reference_instances"]])
        x.append([r["score_mean"],r["score_min"],r["foreground_fraction"],r["overlap_fraction"],v["predicted_instances"]])
        delta=z[1:]-z[0]
        g=np.array([1-t["anchor_union_iou"] for t in a[1:]])
        generic.append(g);specific.append(delta.T);full.append(np.r_[g,delta.ravel()])
        gen.append(c["genotype"])
    f,y,x,raw,generic,specific,full=map(lambda a:np.asarray(a,float),(f,y,x,raw,generic,specific,full))
    groups=np.array(gen);names=sorted(set(gen),key=lambda g:d.stable("ceva-fold-v01:"+g))
    records=[]
    for fold in range(3):
        held=names[fold*7:(fold+1)*7];te=np.flatnonzero(np.isin(groups,held));tr=np.flatnonzero(~np.isin(groups,held))
        residual=y-f
        predictions={"identity":f[te],"uniform_tta_mean":raw[te].mean(1),"uniform_tta_median":np.median(raw[te],axis=1)}
        for method,features in (("identity_ridge",x),("generic_probe_ridge",np.c_[x,generic]),("full_probe_ridge",np.c_[x,full])):
            predictions[method]=f[te]+d.ridge(features[tr],residual[tr],features[te])
        predictions["task_specific_probe_ridge"]=f[te]+np.column_stack([
            d.ridge(np.c_[x,specific[:,j,:]][tr],residual[tr,j:j+1],np.c_[x,specific[:,j,:]][te]).ravel() for j in range(2)])
        scale=np.maximum(y[tr].std(0),[.01,1.])
        for method,pred in predictions.items():
            e=np.clip(pred,0,[1.,31.])-y[te]
            records.append({"fold":fold,"method":method,"plants":len(te),"held_genotypes":held,
                "normalized_mse":float(np.mean((e/scale)**2)),"mae":np.abs(e).mean(0).tolist(),"errors":e.tolist()})
    summary=[]
    for method in sorted({r["method"] for r in records}):
        rs=[r for r in records if r["method"]==method]
        summary.append({"method":method,"normalized_rmse":float(np.sqrt(np.mean([r["normalized_mse"] for r in rs]))),
            "mae":np.mean([r["mae"] for r in rs],0).tolist()})
    receipt.update(status="DEVELOPMENT_SCREEN_COMPLETE",summary=summary,records=records,
        limitations=["Same exposed 63 plants, one frame per plant; no independent validation.",
        "Five inference passes per image for TTA methods; identity methods use one. No cost-matched superiority to single-pass methods asserted.",
        "TTA and supervised measurement residual regression are established techniques; no novel method or SOTA claim.",
        "Task-specific and generic features each add four inputs; full probe comparator has more inputs.",
        "No longitudinal or agent efficacy tested. No target cohort labels or new annotations used."])
    pilot.write(OUT/"score.json",receipt)
    print(json.dumps(summary,indent=2));print("PROBE_SCORE_SHA256="+prev.sha(OUT/"score.json"))

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("action",choices=["run","score"]);p.add_argument("--shard",type=int,choices=range(SHARDS))
    a=p.parse_args()
    if a.action=="run":
        if a.shard is None:p.error("--shard required")
        run(a.shard)
    else:score()
if __name__=="__main__":main()
