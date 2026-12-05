"""Case 3 adapter compatibility, separately from the frozen Phase 8 method.

Prepare on login node, run offline in one GPU allocation. The historical
base revision is unknown; the currently resolved base is pinned for this
execution only. No training, accuracy claim, provider call or model-zoo edit.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
ADAPTER="fengchen025/winter-wheat_nutri-defi-identify_dndww20_dino2b_lora"
REV="1b2f6bfd4ccb0f28bfe8757f8468161cfa7104be"
BASE="facebook/dinov2-base"
META=ROOT/"data/_staging/phase5_case3_lora_metadata_20261129.json"
META_SHA="97d3d72d097cf867be2df7374b32acce8833f398d30782084dbc278bbda71752"
PREP=ROOT/"data/_staging/phase5_case3_lora_pinned_v0.1.json"
OUT=ROOT/"results/maf_gpu_case3_lora_pinned_official_sample_v0.1"
OLD=ROOT/"results/maf_gpu_case3_fullft_official_sample"
IMAGE=OLD/"dnd_diko_wwwr_official_example_montage.png"
ADAPTER_FILES=("adapter_config.json","adapter_model.safetensors","preprocessor_config.json","README.md")
BASE_FILES=("config.json","model.safetensors")

def sha(p):
    with Path(p).open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def save(p,obj):
    with p.open("x",encoding="utf-8") as f: json.dump(obj,f,indent=2,sort_keys=True,allow_nan=False); f.write("\n")

def read(p): return json.loads(p.read_text())

def inventory(p,names): return {n:sha(p/n) for n in names}

def prepare():
    from huggingface_hub import HfApi,snapshot_download
    from safetensors import safe_open
    if PREP.exists(): raise FileExistsError(PREP)
    if sha(META)!=META_SHA: raise ValueError("metadata receipt drift")
    old=read(OLD/"gpu_execution_evidence.json")
    if sha(IMAGE)!=old["input_sha256"]: raise ValueError("sample identity mismatch")
    ap=Path(snapshot_download(ADAPTER,revision=REV,allow_patterns=list(ADAPTER_FILES)))
    if ap.name!=REV: raise ValueError("adapter revision drift")
    if sha(ap/"adapter_config.json")!=read(META)["adapter_config_sha256"]: raise ValueError("adapter config drift")
    if (ap/"adapter_model.safetensors").stat().st_size!=1229892: raise ValueError("adapter size drift")
    cfg=read(ap/"adapter_config.json")
    if cfg["base_model_name_or_path"]!=BASE or cfg.get("revision") is not None: raise ValueError("unexpected base metadata")
    processor=read(ap/"preprocessor_config.json")
    id2=processor.get("id2label")
    l2=processor.get("label2id")
    if not isinstance(id2,dict) or not isinstance(l2,dict) or set(id2)!=set(map(str,range(7))) or len(l2)!=7 or any(l2.get(v)!=int(k) for k,v in id2.items()):
        raise ValueError("adapter-owned seven-class label map missing or inconsistent; do not guess mapping")
    with safe_open(ap/"adapter_model.safetensors",framework="pt",device="cpu") as f:
        shapes={k:list(f.get_slice(k).get_shape()) for k in f.keys()}
    w={k:v for k,v in shapes.items() if "classifier" in k and k.endswith(".weight")}
    b={k:v for k,v in shapes.items() if "classifier" in k and k.endswith(".bias")}
    if len(w)!=1 or len(b)!=1 or any(v[0]!=7 for v in [*w.values(),*b.values()]):
        raise ValueError("adapter classifier shape mismatch")
    if not any("lora_A" in k for k in shapes) or not any("lora_B" in k for k in shapes): raise ValueError("missing LoRA tensors")
    rev=HfApi().model_info(BASE).sha
    if not isinstance(rev,str) or len(rev)!=40: raise ValueError("base revision unresolved")
    bp=Path(snapshot_download(BASE,revision=rev,allow_patterns=list(BASE_FILES)))
    if bp.name!=rev: raise ValueError("base snapshot mismatch")
    record={"status":"PINNED_COMPATIBILITY_INPUTS_NOT_HISTORICAL_REPRODUCTION",
            "adapter_repo":ADAPTER,"adapter_revision":REV,"adapter_path":str(ap),
            "adapter_files_sha256":inventory(ap,ADAPTER_FILES),
            "base_repo":BASE,"base_revision":rev,"base_path":str(bp),
            "base_files_sha256":inventory(bp,BASE_FILES),
            "historical_base_revision_known":False,"id2label":id2,"label2id":l2,
            "tensor_shapes":shapes,"image_sha256":sha(IMAGE),"script_sha256":sha(__file__),
            "accuracy_claim_authorized":False,"training_reproduced":False}
    save(PREP,record)
    print("ADAPTER_LABEL_MAP="+json.dumps(id2,sort_keys=True))
    print("ADAPTER_CLASSIFIER_SHAPES="+json.dumps({**w,**b},sort_keys=True))
    print("CURRENT_PINNED_BASE_REVISION="+rev)
    print("PREPARATION_SHA256="+sha(PREP))
    print("LORA_PREPARATION_COMPLETE=true")

def run(expected_sha):
    if not os.environ.get("SLURM_JOB_ID"): raise ValueError("GPU allocation required")
    if os.environ.get("HF_HUB_OFFLINE")!="1" or os.environ.get("TRANSFORMERS_OFFLINE")!="1": raise ValueError("offline environment required")
    if not expected_sha or sha(PREP)!=expected_sha: raise ValueError("preparation digest mismatch")
    m=read(PREP)
    if m["script_sha256"]!=sha(__file__) or m["adapter_revision"]!=REV or m["base_repo"]!=BASE: raise ValueError("prepared inputs changed")
    ap,bp=Path(m["adapter_path"]),Path(m["base_path"])
    if ap.name!=REV or bp.name!=m["base_revision"] or inventory(ap,ADAPTER_FILES)!=m["adapter_files_sha256"] or inventory(bp,BASE_FILES)!=m["base_files_sha256"] or sha(IMAGE)!=m["image_sha256"]: raise ValueError("input bytes changed")
    import torch
    from unittest.mock import patch
    from safetensors.torch import load_file
    from peft import get_peft_model_state_dict
    import pandas as pd
    from functions import image_classification as ic
    if not torch.cuda.is_available(): raise ValueError("CUDA missing")
    if OUT.exists(): raise FileExistsError(OUT)
    original_base=ic.AutoModelForImageClassification.from_pretrained
    original_peft=ic.PeftModel.from_pretrained
    checks={"base_loads":0,"adapter_loads":0,"verified_adapter_tensors":0}
    def pinned_base(model_id,*args,**kwargs):
        if model_id!=BASE: raise ValueError("unexpected base model")
        kwargs.update(local_files_only=True,use_safetensors=True,trust_remote_code=False)
        checks["base_loads"]+=1
        return original_base(str(bp),*args,**kwargs)
    def verified_adapter(model,checkpoint,*args,**kwargs):
        if Path(checkpoint)!=ap: raise ValueError("unexpected adapter path")
        kwargs["local_files_only"]=True
        loaded=original_peft(model,checkpoint,*args,**kwargs)
        observed=get_peft_model_state_dict(loaded)
        expected=load_file(str(ap/"adapter_model.safetensors"))
        for key,tensor in expected.items():
            if key not in observed or not torch.equal(observed[key].detach().cpu(),tensor.to(observed[key].dtype)):
                raise ValueError("adapter tensor missing or unequal: "+key)
        checks["adapter_loads"]+=1
        checks["verified_adapter_tensors"]=len(expected)
        return loaded
    OUT.mkdir(mode=0o700,parents=True)
    start=time.perf_counter()
    with patch.object(ic.AutoModelForImageClassification,"from_pretrained",side_effect=pinned_base), patch.object(ic.PeftModel,"from_pretrained",side_effect=verified_adapter):
        ic.infer_image_classification(image_urls=[str(IMAGE)],checkpoint=str(ap),batch_size=1,device="cuda",output_dir=str(OUT))
    elapsed=time.perf_counter()-start
    if checks["base_loads"]!=1 or checks["adapter_loads"]!=1 or checks["verified_adapter_tensors"]!=len(m["tensor_shapes"]): raise ValueError("adapter execution not verified")
    result=OUT/"img_classification_results.csv"
    df=pd.read_csv(result)
    if len(df)!=1: raise ValueError("expected single row")
    row=df.iloc[0]
    i=int(row.class_ids); score=float(row.class_scores)
    if str(i) not in m["id2label"] or str(row.class_labels)!=m["id2label"][str(i)] or not math.isfinite(score) or not 0<=score<=1: raise ValueError("invalid output")
    record={"status":"LORA_GPU_COMPATIBILITY_ONLY","preparation_sha256":expected_sha,
            "source_function_sha256":sha(ROOT/"functions/image_classification.py"),
            "device":torch.cuda.get_device_name(0),"torch_version":torch.__version__,
            "slurm_job_id":os.environ["SLURM_JOB_ID"],"elapsed_seconds":elapsed,
            "result_sha256":sha(result),"prediction":{"id":i,"label":str(row.class_labels),"score":score},
            "checks":checks,"historical_base_revision_known":False,"accuracy_claim_authorized":False,
            "training_reproduced":False,"provider_calls":0,"input_scope":"official example montage, not labelled test image"}
    save(OUT/"gpu_execution_evidence.json",record)
    print(json.dumps(record,indent=2))
    print("CASE3_PINNED_LORA_GPU_COMPATIBILITY_PASS=true")

if __name__=="__main__":
    os.umask(0o077)
    if os.environ.get("OPENROUTER_API_KEY"): raise ValueError("remove provider credential")
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["prepare","run"])
    p.add_argument("--preparation-sha")
    a=p.parse_args()
    if a.stage=="prepare": prepare()
    else: run(a.preparation_sha)
