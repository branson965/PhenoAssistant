"""Identity-only measurement runner, internal AI-assisted research code.
Smoke: three previously exposed plants, exact historical endpoint replay.
Prospective: externally approved, hash-bound image-only manifest required.
No prospective split is generated here. The release attestation is a local
integrity gate, not authentication of reviewers or an independent custody system.
Run with read-only access to raw images and NO access to reference files.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
ST=ROOT/"data/_staging"
DEV=ST/"phenoleaf_ts_reciprocal_v0.1"
EXPOSURE_SHA="177db3cba1126dd7025af210a0c6d21f1117afc44ae795f80292c3ec17bd527a"
DEV_SHA="b3461d3eb709987adac3e3126d6f5fc8970dcba50c3d0808bc02c45023fb4d93"
REPORT_SHA="9be2b13316325f0959db50e5361b0d06ad39fd2469101615006c4a87ca78be5d"
FREEZE=(22,"25a6865458f29d5a91000de0cbca3dea8c1773cca8701af5f50f155205a6a294")
MODEL="fengchen025/arabidopsis_leaf-instance-segmentation_cvppp2017-a1a4_m2fb_fullft"
REV="a75bc3d595148ebc62afad7c9800908279e7aea8"
WEIGHT_SHA="d74434a1b0d44d0483a35cca605924ac954dca135fffdc2dab2f4e758fd14d67"
ID_RE=re.compile(r"[A-Za-z0-9_-]{1,128}")
SHA_RE=re.compile(r"[0-9a-f]{64}")

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def read(path,digest):
    if not isinstance(digest,str) or not SHA_RE.fullmatch(digest) or sha(path)!=digest:
        raise ValueError("hash drift: "+str(path))
    return json.loads(Path(path).read_text())
def write(path,obj):
    with path.open("x") as f:
        json.dump(obj,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n");f.flush();os.fsync(f.fileno())
def freeze():
    from scripts.research.verify_phenoguard_method_freeze import verify_manifest
    if verify_manifest()!=FREEZE:raise ValueError("Phase 7 freeze drift")
def validate_rows(rows,allowed,bins):
    if not isinstance(rows,list) or not rows:raise ValueError("empty image manifest")
    ids=set(); keys=set(); hashes=set(); paths=set()
    for r in rows:
        if set(r)!={"id","genotype","replicate","time_bin","path","sha256","dimensions"}:
            raise ValueError("unexpected image manifest fields (reference leakage?)")
        i=r["id"];g=(r["genotype"],r["replicate"]);b=r["time_bin"]
        if not isinstance(i,str) or not ID_RE.fullmatch(i) or i in ids:
            raise ValueError("invalid/duplicate case ID")
        if g not in allowed or b not in bins or (g,b) in keys:
            raise ValueError("invalid/duplicate plant-timepoint")
        if not isinstance(r["sha256"],str) or not SHA_RE.fullmatch(r["sha256"]) or r["sha256"] in hashes:
            raise ValueError("invalid/duplicate image content")
        p=Path(r["path"])
        if p.is_absolute() or ".." in p.parts or p.suffix.lower()!=".png" or str(p) in paths:
            raise ValueError("unsafe/duplicate relative PNG path")
        d=r["dimensions"]
        if not isinstance(d,list) or len(d)!=2 or any(type(v)!=int or v<=0 for v in d):
            raise ValueError("invalid dimensions")
        ids.add(i);keys.add((g,b));hashes.add(r["sha256"]);paths.add(str(p))
    if keys!={(g,b) for g in allowed for b in bins}:
        raise ValueError("plant/timepoint inventory incomplete")
def image_path(base,row):
    p=(base/row["path"]).resolve(strict=True)
    if not p.is_relative_to(base.resolve()) or not p.is_file() or sha(p)!=row["sha256"]:
        raise ValueError("image path/bytes drift")
    return p
def approve_fields(r,role):
    if r.get("schema")!="phenoguard-human-release-v0.1" or r.get("role")!=role:
        raise ValueError("wrong release schema/role")
    for k in ("scientific_protocol_approved","checkpoint_training_overlap_cleared","custodian_approved","image_only_manifest_approved"):
        if r.get(k) is not True:raise ValueError("unapproved: "+k)
    for k in ("protocol_sha256","split_sha256","image_manifest_sha256","runner_sha256"):
        if not isinstance(r.get(k),str) or not SHA_RE.fullmatch(r[k]):
            raise ValueError("missing approval binding: "+k)
    for k in ("custodian","domain_reviewer","scientific_author","approved_at"):
        if not isinstance(r.get(k),str) or not r[k].strip():
            raise ValueError("missing reviewer attestation: "+k)
    if role=="evaluation" and (not isinstance(r.get("frozen_calibration_policy_sha256"),str) or not SHA_RE.fullmatch(r["frozen_calibration_policy_sha256"])):
        raise ValueError("evaluation requires frozen calibration policy binding")
def load_prospective(args):
    # Only release and metadata are read here; pixels opened later on GPU.
    r=read(args.release,args.release_sha)
    approve_fields(r,args.role)
    if r["runner_sha256"]!=sha(Path(__file__)):raise ValueError("runner not approved")
    if sha(args.protocol)!=r["protocol_sha256"]:raise ValueError("protocol drift")
    if args.role=="evaluation":
        if args.policy is None or sha(args.policy)!=r["frozen_calibration_policy_sha256"]:
            raise ValueError("policy drift")
    split=read(args.split,r["split_sha256"])
    e=read(ST/"phenoguard_exposure_exclusion_receipt_v0.1.json",EXPOSURE_SHA)
    if split.get("exposure_sha256")!=EXPOSURE_SHA or split.get("schema")!="phenoguard-custodian-split-v0.1":
        raise ValueError("split binding drift")
    allowed={tuple(g) for g in e["candidate_groups"]}
    a={tuple(g) for g in split["calibration_groups"]}
    b={tuple(g) for g in split["evaluation_groups"]}
    if not a or not b or a&b or a|b!=allowed or len(a)!=len(split["calibration_groups"]) or len(b)!=len(split["evaluation_groups"]):
        raise ValueError("invalid specimen partition")
    selected=a if args.role=="calibration" else b
    doc=read(args.manifest,r["image_manifest_sha256"])
    if set(doc)!={"schema","role","split_sha256","rows"} or doc["schema"]!="phenoguard-image-only-v0.1" or doc["role"]!=args.role or doc["split_sha256"]!=r["split_sha256"]:
        raise ValueError("image manifest binding drift")
    bins=split["time_bins"]
    if not isinstance(bins,list) or not bins or len(set(bins))!=len(bins) or not set(bins)<={"early","middle","late"}:
        raise ValueError("invalid time bins")
    validate_rows(doc["rows"],selected,bins)
    return doc["rows"],args.manifest.parent,{"scope":"APPROVED_PROSPECTIVE_IDENTITY_INFERENCE",
        "role":args.role,"release_sha256":args.release_sha,"split_sha256":r["split_sha256"],
        "protocol_sha256":r["protocol_sha256"],"image_manifest_sha256":r["image_manifest_sha256"]}
def selftest():
    g=("g","p");row={"id":"case1","genotype":"g","replicate":"p","time_bin":"middle","path":"case1.png","sha256":"1"*64,"dimensions":[20,30]}
    validate_rows([row],{g},["middle"])
    for rr in ([dict(row,reference_count=1)],[dict(row,path="../bad.png")],[row,row],[]):
        try:validate_rows(rr,{g},["middle"])
        except ValueError:pass
        else:raise AssertionError("invalid input accepted")
    try:approve_fields({},"evaluation")
    except ValueError:pass
    else:raise AssertionError("missing approval accepted")
    print("RUNNER_SCHEMA_SELFTEST_PASS=true")
def model_load(m):
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoImageProcessor,Mask2FormerForUniversalSegmentation
    if not os.environ.get("SLURM_JOB_ID") or not torch.cuda.is_available():
        raise ValueError("Slurm GPU allocation required")
    if os.environ.get("OPENROUTER_API_KEY") or os.environ.get("HF_HUB_OFFLINE")!="1" or os.environ.get("TRANSFORMERS_OFFLINE")!="1":
        raise ValueError("offline environment guard")
    freeze()
    snap=Path(snapshot_download(repo_id=MODEL,revision=REV,local_files_only=True))
    observed={p.relative_to(snap).as_posix():sha(p) for p in sorted(snap.rglob("*")) if p.is_file()}
    if snap.name!=REV or observed!=m["ara_snapshot_files"] or observed["model.safetensors"]!=WEIGHT_SHA:
        raise ValueError("checkpoint drift")
    proc=AutoImageProcessor.from_pretrained(str(snap),local_files_only=True)
    proc.do_normalize=proc.do_resize=proc.do_rescale=True
    l2i=json.loads((snap/"label2id.json").read_text());i2l=json.loads((snap/"id2label.json").read_text())
    model=Mask2FormerForUniversalSegmentation.from_pretrained(str(snap),label2id=l2i,id2label=i2l,ignore_mismatched_sizes=False,local_files_only=True).to("cuda").eval()
    return torch,proc,model,i2l
def infer_one(runtime,path,dimensions):
    import numpy as np
    from PIL import Image
    torch,proc,model,i2l=runtime
    with Image.open(path) as source:
        if source.mode!="RGB" or source.getexif().get(274,1)!=1:
            raise ValueError("unexpected image mode/orientation")
        im=source.copy()
    if list(im.size)!=dimensions:raise ValueError("image dimensions drift")
    with torch.no_grad():
        result=model(**proc(images=[im],return_tensors="pt").to("cuda"))
        out=proc.post_process_instance_segmentation(result,threshold=.8,target_sizes=[im.size[::-1]],return_binary_maps=True)[0]
    info=out["segments_info"]
    if any(str(i2l[str(s["label_id"])]).casefold()!="leaf" for s in info):raise ValueError("non-leaf label")
    if info:
        masks=out["segmentation"].detach().cpu().numpy().astype(bool)
        if masks.shape!=(len(info),im.height,im.width) or not masks.reshape(len(info),-1).any(1).all():
            raise ValueError("invalid masks")
        union=masks.any(0);parity=np.logical_xor.reduce(masks,axis=0)
    else:union=np.zeros((im.height,im.width),bool);parity=union.copy()
    scores=[float(s["score"]) for s in info]
    if not all(math.isfinite(s) and 0<=s<=1 for s in scores):raise ValueError("invalid confidence")
    area=int(union.sum());xor=int(parity.sum())
    return {"area_px":area,"area_fraction":area/(im.height*im.width),"count":len(info),
            "score_mean":float(np.mean(scores)) if scores else None,"score_min":min(scores) if scores else None,
            "overlap_fraction":(area-xor)/area if area else None,
            "xor_area_px":xor,"union_mask_sha256":hashlib.sha256(np.packbits(union).tobytes()).hexdigest()}
def execute(rows,base,meta,out,expected=None):
    if out.exists():raise FileExistsError(out)
    m=read(DEV/"manifest.json",DEV_SHA)
    runtime=model_load(m)
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    write(out/"run_manifest.json",{**meta,"runner_sha256":sha(Path(__file__)),"checkpoint_revision":REV,
        "checkpoint_weight_sha256":WEIGHT_SHA,"job_id":os.environ["SLURM_JOB_ID"],
        "gpu":runtime[0].cuda.get_device_name(0),"registered_ids":[r["id"] for r in rows],"provider_calls":0})
    terminals=[];mismatches=[]
    for r in rows:
        start=time.monotonic()
        result={"id":r["id"],"image_sha256":r["sha256"],"dimensions":r["dimensions"],"state":"FAILED",
            "run_manifest_sha256":sha(out/"run_manifest.json")}
        try:
            path=image_path(base,r)
            result.update(infer_one(runtime,path,r["dimensions"]))
            result["state"]="SUCCEEDED"
        except Exception as exc:
            result.update(failure_type=type(exc).__name__,failure_message=str(exc)[:500])
        result["elapsed_seconds"]=time.monotonic()-start
        if expected is not None:
            old=expected[r["id"]]
            if result["state"]!="SUCCEEDED" or result["count"]!=old["predicted_instances"] or result["area_px"]!=old["projected_union_area_px"] or result["xor_area_px"]!=old["historical_xor_area_px"]:
                mismatches.append(r["id"])
        p=out/(r["id"]+".terminal.json")
        write(p,result);terminals.append({"id":r["id"],"sha256":sha(p),"state":result["state"]})
        print(json.dumps(result,sort_keys=True),flush=True)
    receipt={"scope":meta["scope"],"run_manifest_sha256":sha(out/"run_manifest.json"),
             "terminal_records":terminals,"registered":len(rows),
             "succeeded":sum(t["state"]=="SUCCEEDED" for t in terminals),
             "identity_replay_mismatches":mismatches if expected is not None else None,"provider_calls":0}
    write(out/"receipt.json",receipt)
    print("RUN_RECEIPT_SHA256="+sha(out/"receipt.json"))
    if expected is not None:
        if mismatches:raise AssertionError("historical identity replay failed")
        print("PHENOGUARD_RUNNER_SMOKE_PASS=true")
    else:print("PHENOGUARD_PROSPECTIVE_TERMINALS_COMPLETE=true")
def smoke(out):
    m=read(DEV/"manifest.json",DEV_SHA);old=read(DEV/"report.json",REPORT_SHA)
    cases=sorted((c for c in m["cases"] if c["time_bin"]=="middle"),key=lambda c:(c["genotype"],c["replicate"]))
    assert len(cases)==63
    selected=[];seen=set()
    for c in cases:
        if c["genotype"] not in seen:
            selected.append(c);seen.add(c["genotype"])
        if len(selected)==3:break
    historical={r["case"]:r["models"]["arabidopsis_mask2former"]["metrics"] for r in old["rows"]}
    rows=[{"id":"case_"+str(c["case"]),"genotype":c["genotype"],"replicate":c["replicate"],"time_bin":"middle",
           "path":c["file_name"],"sha256":c["sha256"],"dimensions":c["dimensions"]} for c in selected]
    validate_rows(rows,{(c["genotype"],c["replicate"]) for c in selected},["middle"])
    execute(rows,ROOT,{"scope":"EXPOSED_DEVELOPMENT_ENGINEERING_SMOKE","new_prospective_access":False,
        "historical_manifest_sha256":DEV_SHA,"historical_report_sha256":REPORT_SHA},out,
        {"case_"+str(c["case"]):historical[c["case"]] for c in selected})
if __name__=="__main__":
    os.umask(0o077)
    if not __debug__:raise RuntimeError("assertions required")
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="mode",required=True)
    sub.add_parser("selftest")
    s=sub.add_parser("smoke");s.add_argument("--out",type=Path,required=True)
    r=sub.add_parser("infer");r.add_argument("--role",choices=("calibration","evaluation"),required=True)
    for k in ("release","protocol","split","manifest","out"):r.add_argument("--"+k,type=Path,required=True)
    r.add_argument("--release-sha",required=True);r.add_argument("--policy",type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest()
    elif a.mode=="smoke":smoke(a.out)
    else:
        rows,base,meta=load_prospective(a)
        execute(rows,base,meta,a.out)
