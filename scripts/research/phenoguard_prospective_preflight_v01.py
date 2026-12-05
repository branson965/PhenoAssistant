"""Prospective infrastructure qualification, NOT protocol approval or split release.
Local preflight uses only pinned inventory metadata; no archive member is opened.
Optional chronology accesses public Hugging Face metadata, never weights or pixels.
No candidate roles are assigned, no model fitting, no inference, no provider calls.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import os
import re
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath

ROOT=Path(__file__).resolve().parents[2]
ST=ROOT/"data/_staging"
SRC=ST/"phenoleaf_ts_source_v0.1"
DEV=ST/"phenoleaf_ts_reciprocal_v0.1"
MODEL="fengchen025/arabidopsis_leaf-instance-segmentation_cvppp2017-a1a4_m2fb_fullft"
REV="a75bc3d595148ebc62afad7c9800908279e7aea8"
WEIGHT_SHA="d74434a1b0d44d0483a35cca605924ac954dca135fffdc2dab2f4e758fd14d67"
PINS={
 "inventory":(SRC/"inventory.json","9f5acca765bf046461e702001ed3eae794027a471784fc6565a78660b36d0c92"),
 "manifest":(DEV/"manifest.json","b3461d3eb709987adac3e3126d6f5fc8970dcba50c3d0808bc02c45023fb4d93"),
 "exposure":(ST/"phenoguard_exposure_exclusion_receipt_v0.1.json","177db3cba1126dd7025af210a0c6d21f1117afc44ae795f80292c3ec17bd527a"),
 "arithmetic":(ST/"phenoguard_arithmetic_readiness_v0.1.json","731b3467926c3297128ebaae3f26fa5104e9fa4adbe0672f283eba4958b303f2"),
}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(k):
    p,h=PINS[k]
    if sha(p)!=h: raise ValueError("source hash drift: "+k)
    return json.loads(p.read_text())
def stamp(s):
    matches=re.findall(r"(?<!\d)(\d{4}_\d{2}_\d{2}_\d{2}_\d{2}_\d{2})(?!\d)",s)
    if len(matches)!=1: raise ValueError("ambiguous acquisition timestamp")
    return dt.datetime.strptime(matches[0],"%Y_%m_%d_%H_%M_%S")

def quotas(counts,target):
    """Outcome-blind quota arithmetic ONLY, not specimen assignment.
    Singleton strata test-only; for others retain >=1 per role.
    Minimise sum of squared deviations from proportional allocation.
    Deterministic tie break; no random seed or actual specimen selection.
    """
    n=sum(counts.values())
    q={g:int(v>=2) for g,v in counts.items()}
    if not sum(q.values())<=target<=sum(v-1 for v in counts.values()):
        raise ValueError("infeasible calibration target")
    desired={g:target*v/n for g,v in counts.items()}
    while sum(q.values())<target:
        possible=[g for g,v in counts.items() if q[g]<v-1]
        g=min(possible,key=lambda g:(2*(q[g]-desired[g])+1,g))
        q[g]+=1
    assert sum(q.values())==target
    assert all(0<=q[g]<v and (q[g]>=1 or v==1) for g,v in counts.items())
    return q

def selftest():
    counts={"a":1,"b":3,"c":6}
    assert quotas(counts,3)=={"a":0,"b":1,"c":2}
    assert sum(quotas(counts,7).values())==7
    for target in (1,8):
        try: quotas(counts,target)
        except ValueError: pass
        else: raise AssertionError("invalid quota accepted")
    assert stamp("image_2025_01_02_03_04_05")==dt.datetime(2025,1,2,3,4,5)
    print("PROSPECTIVE_PREFLIGHT_SELFTEST_PASS=true")

def inventory():
    inv=read("inventory");m=read("manifest");e=read("exposure");read("arithmetic")
    assert not e["test_split_assigned"] and not e["checkpoint_training_overlap_cleared"]
    assert len(e["candidate_groups"])==253 and len(e["excluded_groups"])==65
    assert sha(SRC/"LICENSE.md")==m["reviewed_linked_license_sha256"]
    assert m["ara_snapshot_files"]["model.safetensors"]==WEIGHT_SHA
    raw={};labels={};suffix=m["label_suffix"]
    for row in inv["members"]:
        p=PurePosixPath(row["path"])
        if p.suffix.lower()!=".png":continue
        assert len(p.parts)==5 and p.parts[0]=="PhenoLeaf-TS_DS"
        assert p.parts[1] in ("01_raw_dataset","02_leaf_labels")
        stem=p.stem
        if p.parts[1]=="02_leaf_labels" and suffix:
            if not stem.endswith(suffix):raise ValueError("label suffix drift")
            stem=stem[:-len(suffix)]
        key=(p.parts[2],p.parts[3],stem)
        dst=raw if p.parts[1]=="01_raw_dataset" else labels
        assert key not in dst
        dst[key]=row
    assert len(raw)==len(labels)==17082 and raw.keys()==labels.keys()
    groups=defaultdict(list)
    for k in raw:
        groups[k[:2]].append(stamp(k[2]))
    candidates={tuple(g) for g in e["candidate_groups"]}
    excluded={tuple(g) for g in e["excluded_groups"]}
    assert set(groups)==candidates|excluded and not candidates&excluded
    return groups,candidates

def save(name,obj):
    out=ST/name
    payload=json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if out.exists():
        if out.read_text()!=payload:raise ValueError("existing receipt differs")
    else:
        with out.open("x") as f:f.write(payload)
    print(json.dumps(obj,indent=2))
    print("RECEIPT_SHA256="+sha(out))

def preflight():
    selftest()
    groups,candidates=inventory()
    counts=Counter(g for g,p in candidates)
    lengths=[len(groups[g]) for g in candidates]
    times=[t for g in candidates for t in groups[g]]
    ambiguous=sum(len(set(groups[g]))!=len(groups[g]) for g in candidates)
    short=sum(len(groups[g])<3 for g in candidates)
    # Keep ineligible plants explicit; do not silently drop them or release.
    if ambiguous or short:
        raise ValueError(f"candidate metadata eligibility requires review: ambiguous={ambiguous} short={short}")
    options=[]
    for n in (60,80,100):
        q=quotas(counts,n)
        test={g:counts[g]-q[g] for g in counts}
        options.append({"hypothetical_calibration_plants":n,"hypothetical_evaluation_plants":253-n,
            "calibration_genotypes":sum(v>0 for v in q.values()),"evaluation_genotypes":len(test),
            "calibration_count_histogram":dict(sorted(Counter(q.values()).items())),
            "evaluation_count_histogram":dict(sorted(Counter(test.values()).items())),
            "calibration_frames_if_three_per_plant":3*n,
            "evaluation_frames_if_three_per_plant":3*(253-n)})
    obj={"scope":"PROSPECTIVE_METADATA_PREFLIGHT_ONLY",
         "source_hashes":{k:v[1] for k,v in PINS.items()},
         "script_sha256":sha(Path(__file__)),
         "paired_raw_label_entries":17082,"candidate_plants":len(candidates),
         "candidate_frames":sum(lengths),"candidate_genotypes":len(counts),
         "singleton_genotypes":sum(v==1 for v in counts.values()),
         "candidate_sequence_lengths":{"min":min(lengths),"max":max(lengths)},
         "ambiguous_candidate_timestamps":ambiguous,"short_candidate_sequences":short,
         "candidate_filename_timestamp_min":min(times).isoformat(),
         "candidate_filename_timestamp_max":max(times).isoformat(),
         "all_filename_timestamp_min":min(t for v in groups.values() for t in v).isoformat(),
         "all_filename_timestamp_max":max(t for v in groups.values() for t in v).isoformat(),
         "quota_options_not_assignments":options,
         "roles_assigned":False,"scientific_protocol_approved":False,
         "checkpoint_training_overlap_cleared":False,
         "candidate_images_opened":False,"candidate_masks_opened":False,
         "gpu_calls":0,"provider_calls":0}
    save("phenoguard_prospective_preflight_v0.1.json",obj)
    print("PHENOGUARD_PROSPECTIVE_PREFLIGHT_PASS=true")

def chronology():
    from huggingface_hub import HfApi
    groups,candidates=inventory()
    api=HfApi()
    info=api.model_info(MODEL,revision=REV,files_metadata=True,token=False)
    assert info.sha==REV
    weights=next(s for s in info.siblings if s.rfilename=="model.safetensors")
    lfs=weights.lfs
    digest=lfs.get("sha256") if isinstance(lfs,dict) else getattr(lfs,"sha256",None)
    assert digest==WEIGHT_SHA
    commits=api.list_repo_commits(MODEL,revision=REV,token=False)
    matches=[c for c in commits if c.commit_id==REV]
    assert len(matches)==1
    date=matches[0].created_at
    assert date.tzinfo is not None
    cutoff=date.astimezone(dt.timezone.utc).date()
    # Compare calendar dates, excluding same-day ambiguity from strong claims.
    all_times=[t.date() for v in groups.values() for t in v]
    cand_times=[t.date() for g in candidates for t in groups[g]]
    def counts(ts):
        return {"before_checkpoint_commit_date":sum(t<cutoff for t in ts),
                "same_checkpoint_commit_date":sum(t==cutoff for t in ts),
                "after_checkpoint_commit_date":sum(t>cutoff for t in ts)}
    obj={"scope":"PUBLIC_CHECKPOINT_AND_FILENAME_CHRONOLOGY_ONLY",
         "source_hashes":{k:v[1] for k,v in PINS.items()},
         "model_id":MODEL,"exact_revision":REV,"remote_weight_lfs_sha256":digest,
         "commit_created_at":date.isoformat(),"commit_title":matches[0].title,
         "all_frames":counts(all_times),"candidate_frames":counts(cand_times),
         "training_manifest_obtained":False,"checkpoint_training_overlap_cleared":False,
         "filename_dates_verified_as_acquisition_dates":False,
         "roles_assigned":False,"candidate_images_opened":False,"candidate_masks_opened":False,
         "gpu_calls":0,"provider_calls":0,
         "limitations":["Filename dates require independent source verification.",
                        "Commit date proves public revision chronology, not complete training-set provenance.",
                        "No weights, archive members, masks or candidate outcomes downloaded."]}
    save("phenoguard_checkpoint_chronology_v0.1.json",obj)
    print("PHENOGUARD_CHECKPOINT_CHRONOLOGY_PASS=true")

if __name__=="__main__":
    os.umask(0o077)
    if not __debug__:raise RuntimeError("assertions must be enabled")
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("preflight","chronology"))
    a=p.parse_args()
    if a.mode=="preflight":preflight()
    else:chronology()
