"""Internal AI-assisted engineering smoke: official ReLeaf weights, synthetic
RGB arrays only. No dataset archive access, model tuning, or scientific claims.
Run in isolated environment; loading third-party .pt requires publisher trust
(the pinned digest checks integrity, not safety). Offline flags are not a sandbox.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
ST=ROOT/"data/_staging/external_source_metadata_v0.1"
OUT=ST/"releaf_synthetic_smoke_v0.1"
WEIGHTS=ST/"releaf-yolo26m-768.pt"
WEIGHT_SHA="b0b3ae14c42d0789ee2709e536bf9721cfba4d7c54f5d42bdc572ef36d328cc9"
STAGE_SHA="718fd651041dcf0b824433fc64fb3dde7d3ca8472529dc349a27445215a46b27"
UPSTREAM_REV="42023f20e05b98a844c0d3abd24c121f1e73661d"
LICENSE_SHA="1349a4b6148492b44f629e64eed676612e234fe9a839e4f3b277c1482c8849f1"

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def write(p,obj):
    with p.open("x") as f:
        json.dump(obj,f,sort_keys=True,indent=2,allow_nan=False);f.write("\n")

def metrics(masks,scores,h,w):
    masks=np.asarray(masks)
    scores=np.asarray(scores,dtype=float)
    if masks.ndim!=3 or masks.shape[1:]!=(h,w) or len(masks)!=len(scores):
        raise ValueError("mask/score dimensions differ")
    if not np.isin(masks,[0,1]).all() or not np.isfinite(scores).all() or not ((scores>=0)&(scores<=1)).all():
        raise ValueError("invalid mask or confidence")
    m=masks.astype(bool)
    if len(m) and not m.reshape(len(m),-1).any(1).all():raise ValueError("empty instance mask")
    union=m.any(0);n=len(m);area=int(union.sum());total=int(m.sum())
    return {"count":n,"area_px":area,"area_fraction":area/(h*w),
            "sum_instance_area_px":total,"excess_instance_area_px":total-area,
            "score_mean":float(scores.mean()) if n else None,
            "score_min":float(scores.min()) if n else None,
            "union_mask_sha256":hashlib.sha256(np.packbits(union).tobytes()).hexdigest()}

def selftest():
    m=np.zeros((2,10,10),dtype=np.uint8);m[0,:5,:5]=1;m[1,2:7,2:7]=1
    a=metrics(m,[.5,.6],10,10)
    assert a["count"]==2 and a["area_px"]==41 and a["excess_instance_area_px"]==9
    assert metrics(np.empty((0,10,10),np.uint8),[],10,10)["area_px"]==0
    try:metrics(np.full((1,10,10),2),[.5],10,10)
    except ValueError:pass
    else:raise AssertionError("nonbinary mask accepted")
    print("RELEAF_SCALAR_SELFTEST_PASS=true",flush=True)

def cases():
    # Synthetic geometry only, no scientific or biological labels.
    a=np.zeros((320,480,3),np.uint8)
    b=np.full((480,320,3),100,np.uint8)
    yy,xx=np.ogrid[:480,:320]
    for x,y in [(90,180),(180,250),(130,300)]:
        b[((xx-x)/70)**2+((yy-y)/95)**2<1]=[40,160,50]
    c=np.random.default_rng(20261130).integers(0,256,(257,389,3),dtype=np.uint8)
    return [("blank",a),("synthetic_ellipses",b),("synthetic_noise",c)]

def main():
    os.umask(0o077)
    if not __debug__:raise RuntimeError("assertions required")
    selftest()
    if not os.environ.get("SLURM_JOB_ID") or os.environ.get("OPENROUTER_API_KEY") or os.environ.get("HF_HUB_OFFLINE")!="1" or os.environ.get("YOLO_OFFLINE")!="true":
        raise ValueError("GPU allocation/offline/credential guard")
    if sha(WEIGHTS)!=WEIGHT_SHA or sha(ST/"releaf_staging_receipt_v0.1.json")!=STAGE_SHA:raise ValueError("source drift")
    upstream=ST/"releaf_upstream"
    if subprocess.check_output(["git","-C",str(upstream),"rev-parse","HEAD"],text=True).strip()!=UPSTREAM_REV or sha(upstream/"LICENSE")!=LICENSE_SHA:raise ValueError("upstream drift")
    if OUT.exists():raise FileExistsError(OUT)
    import torch, ultralytics
    from ultralytics import YOLO, settings
    if not torch.cuda.is_available():raise ValueError("CUDA unavailable")
    if ultralytics.__version__!="8.4.55":raise ValueError("unexpected package version")
    settings.update({"sync":False})
    model=YOLO(str(WEIGHTS),task="segment")
    if model.task!="segment":raise ValueError("unexpected model task")
    OUT.mkdir(mode=0o700)
    env=subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True)
    (OUT/"pip-freeze.txt").write_text(env)
    config={"imgsz":768,"conf":.3,"iou":.7,"retina_masks":True,"device":0,"verbose":False,"save":False,"half":False}
    rows=[]
    for ident,im in cases():
        h,w=im.shape[:2]
        torch.cuda.synchronize();start=time.monotonic()
        results=model.predict(source=im,**config)
        torch.cuda.synchronize();elapsed=time.monotonic()-start
        if len(results)!=1:raise ValueError("expected one result")
        r=results[0]
        if tuple(r.orig_shape)!=(h,w):raise ValueError("original dimensions mismatch")
        if r.boxes is None or len(r.boxes)==0:
            if r.masks is not None and len(r.masks):raise ValueError("orphan masks")
            m=np.empty((0,h,w),np.uint8);s=[]
        else:
            if r.masks is None:raise ValueError("missing masks")
            m=r.masks.data.detach().cpu().numpy()
            s=r.boxes.conf.detach().cpu().numpy()
            if not (r.boxes.cls.detach().cpu().numpy()==0).all():raise ValueError("unexpected class")
        row={"id":ident,"input_sha256":hashlib.sha256(im.tobytes()).hexdigest(),"dimensions":[w,h],"elapsed_seconds":elapsed,**metrics(m,s,h,w)}
        rows.append(row);print(json.dumps(row,sort_keys=True),flush=True)
    receipt={"scope":"SYNTHETIC_ENGINEERING_ONLY","checkpoint_sha256":WEIGHT_SHA,"staging_sha256":STAGE_SHA,
      "script_sha256":sha(Path(__file__)),"config":config,"ultralytics":ultralytics.__version__,"torch":torch.__version__,"cuda":torch.version.cuda,
      "gpu":torch.cuda.get_device_name(0),"job_id":os.environ["SLURM_JOB_ID"],"package_freeze_sha256":sha(OUT/"pip-freeze.txt"),
      "rows":rows,"registered":3,"succeeded":3,"candidate_images_opened":False,"candidate_labels_opened":False,"provider_calls":0}
    write(OUT/"receipt.json",receipt)
    print("RECEIPT_SHA256="+sha(OUT/"receipt.json"))
    print("PHENOGUARD_RELEAF_SYNTHETIC_SMOKE_PASS=true")
if __name__=="__main__":main()
