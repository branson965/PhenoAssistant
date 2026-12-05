"""Outcome-blind reference audit and provisional grouped split.
Internal AI-assisted research preparation; not a protocol or release approval.
Custodian execution only. Reads class tokens from source labels for grouping;
opens only selected calibration-proposal image bytes for human review.
Never loads a model or computes numerical reference outcomes.
"""
from __future__ import annotations
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

ROOT=Path(__file__).resolve().parents[2]
ST=ROOT/"data/_staging/external_source_metadata_v0.1"
ARCH=ST/"CropAndWeedAndLeaf.zip"
OUT=ST/"releaf_custodian_review_v0.1"
ARCH_SHA="7139da05bd781e2f615462cf1fbe00d2a1a6dd39e3ee558431f1f6828fae4424"
STAGE_SHA="718fd651041dcf0b824433fc64fb3dde7d3ca8472529dc349a27445215a46b27"
SMOKE_SHA="7b0464d1b9b54d589cc79a323a70f5cdfff150300c6b7cf473c250a29cdd7073"
COMPARATOR_SHA="75ee2f99c43ae20bf656f0cfdd3107bef93523b6ee81259a92906e8080b43c38"
SPECIES=(1,7,13,14,15,18,22,24,26,27,29,30,32,33,34,38,39,66,71,72,77,89,94)
SEED="phenoguard-releaf-review-v01-20261130"
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def stable(x):return digest((SEED+":"+str(x)).encode())
def dump(p,obj):
    with p.open("x") as f:
        json.dump(obj,f,indent=2,sort_keys=True,allow_nan=False);f.write("\n")
def require(ok,msg):
    if not ok:raise ValueError(msg)
def check(p,h):
    require(sha(p)==h,"hash drift: "+str(p))
def group_split(rows,target,species):
    groups=sorted({r["group"] for r in rows})
    gidx={g:i for i,g in enumerate(groups)}
    sidx={s:i for i,s in enumerate(species)}
    n=len(groups);k=len(species)
    require(0<target<n,"invalid allocation")
    counts=np.zeros((k,n))
    for r in rows:counts[sidx[r["species"]],gidx[r["group"]]]+=1
    presence=(counts>0).astype(float)
    support=presence.sum(1)
    require(np.all(support>=3),"species has fewer than three source session groups: review required")
    # Binary group allocations plus continuous per-species imbalance slacks.
    # Minimise deviation from proportional crop counts; deterministic
    # small rank tie-break, not a model performance objective.
    z=np.zeros((1,n+k));z[0,:n]=1
    mat=[z];lo=[target];hi=[target]
    mat.append(np.c_[presence,np.zeros((k,k))])
    lo.extend([2]*k);hi.extend((support-1).tolist())
    quota=counts.sum(1)*target/n
    mat.extend([np.c_[counts,-np.eye(k)],np.c_[-counts,-np.eye(k)]])
    lo.extend([-np.inf]*(2*k));hi.extend(quota.tolist()+(-quota).tolist())
    ranked=sorted(range(n),key=lambda i:stable(groups[i]))
    rank=np.zeros(n)
    for j,i in enumerate(ranked):rank[i]=(j+1)/(n*n*1000)
    obj=np.r_[rank,np.ones(k)]
    result=milp(obj,integrality=np.r_[np.ones(n),np.zeros(k)],
        bounds=Bounds(np.zeros(n+k),np.r_[np.ones(n),np.full(k,np.inf)]),
        constraints=LinearConstraint(np.vstack(mat),np.array(lo),np.array(hi)),
        options={"time_limit":60,"mip_rel_gap":0.0})
    require(result.success and result.x is not None,"no certified optimal feasible grouping: review required")
    choose=np.rint(result.x[:n]).astype(int)
    require(np.max(np.abs(choose-result.x[:n]))<1e-5,"nonintegral assignment")
    cal={g for g,i in gidx.items() if choose[i]}
    ev=set(groups)-cal
    require(len(cal)==target and not cal&ev,"split inventory")
    require(all(len({r["group"] for r in rows if r["species"]==s and r["group"] in cal})>=2 and any(r["group"] in ev for r in rows if r["species"]==s) for s in species),"species support")
    return cal,ev
def select_audit(rows,cal,species):
    selected=[]
    for s in species:
        candidates=sorted((r for r in rows if r["species"]==s and r["group"] in cal),key=lambda r:stable(r["stem"]))
        seen=set()
        for r in candidates:
            if r["group"] in seen:continue
            selected.append(r);seen.add(r["group"])
            if len(seen)==2:break
        require(len(seen)==2,"insufficient distinct review sessions")
    require(len({r["stem"] for r in selected})==2*len(species),"duplicate review case")
    return sorted(selected,key=lambda r:stable("review:"+r["stem"]))
def selftest():
    rows=[{"species":s,"group":str(g),"stem":str(s)+"-"+str(g)} for s in (1,2) for g in range(6)]
    a,b=group_split(rows,3,(1,2))
    require(len(a)==len(b)==3 and not a&b,"synthetic allocation")
    require(len(select_audit(rows,a,(1,2)))==4,"synthetic audit")
    try:group_split(rows,1,(1,2))
    except ValueError:pass
    else:raise AssertionError("infeasible allocation accepted")
    print("GROUPED_REVIEW_SELFTEST_PASS=true",flush=True)
def members(z):
    images={};labels={}
    for x in z.infolist():
        p=PurePosixPath(x.filename)
        require(not p.is_absolute() and ".." not in p.parts and "\\" not in x.filename,"unsafe member")
        if x.is_dir() or len(p.parts)<2:continue
        if p.parts[-2]=="images" and p.suffix.lower() in (".jpg",".jpeg",".png"):d=images
        elif p.parts[-2]=="labels" and p.suffix.lower()==".txt":d=labels
        else:continue
        require(p.stem not in d,"duplicate member")
        d[p.stem]=x
    require(len(images)==345 and set(images)==set(labels),"archive pairing drift")
    return images,labels
def class_id(raw):
    # Only class tokens enter allocation. Full label bytes are necessarily
    # read by the custodian process; polygon/count values are not computed.
    classes=set()
    for line in raw.decode("utf-8").splitlines():
        if not line.strip():continue
        token=line.split(maxsplit=1)[0]
        require(token.isdecimal(),"invalid class token")
        classes.add(int(token))
    require(len(classes)==1 and next(iter(classes)) in SPECIES,"empty or mixed-species label; independent review needed")
    return next(iter(classes))
def main():
    os.umask(0o077)
    require(__debug__,"assertions disabled")
    selftest()
    require(not OUT.exists(),"existing review pack; preserve original")
    check(ARCH,ARCH_SHA)
    check(ST/"releaf_staging_receipt_v0.1.json",STAGE_SHA)
    check(ST/"releaf_synthetic_smoke_v0.1/receipt.json",SMOKE_SHA)
    # Hash-only check; no development score values used for allocation.
    check(ROOT/"data/_staging/phenoguard_releaf_exposed_comparator_v0.1/score.json",COMPARATOR_SHA)
    tmp=Path(tempfile.mkdtemp(prefix=".releaf_review_",dir=ST))
    try:
        with ZipFile(ARCH) as z:
            images,labels=members(z)
            rows=[]
            for stem in sorted(images):
                m=re.fullmatch(r"([A-Za-z0-9_]+)-(\d+)-(\d+)-(\d+)",stem)
                require(m is not None,"unexpected ID")
                subset,session,parent,row=m.groups()
                s=class_id(z.read(labels[stem]))
                rows.append({"stem":stem,"group":subset+"-"+session,"parent":subset+"-"+session+"-"+parent,"species":s})
            require(len({r["group"] for r in rows})==173 and len({r["parent"] for r in rows})==308,"group metadata drift")
            require(set(r["species"] for r in rows)==set(SPECIES),"species inventory differs")
            cal,ev=group_split(rows,60,SPECIES)
            chosen=select_audit(rows,cal,SPECIES)
            chosen_stems={r["stem"] for r in chosen}
            require(len(chosen)==46 and all(r["group"] in cal for r in chosen),"audit containment")
            a=tmp/"stage_a_blind";b=tmp/"stage_b_custodian_only"
            (a/"images").mkdir(parents=True);(b/"published_labels").mkdir(parents=True)
            private=[];public=[]
            for j,r in enumerate(chosen,1):
                ident="R%03d"%j
                image_bytes=z.read(images[r["stem"]])
                suffix=PurePosixPath(images[r["stem"]].filename).suffix.lower()
                file=ident+suffix
                (a/"images"/file).write_bytes(image_bytes)
                label_bytes=z.read(labels[r["stem"]])
                (b/"published_labels"/(ident+".txt")).write_bytes(label_bytes)
                public.append({"review_id":ident,"image_file":file,"image_sha256":digest(image_bytes)})
                private.append({"review_id":ident,**r,"image_sha256":digest(image_bytes),"published_label_sha256":digest(label_bytes)})
            dump(a/"image_inventory.json",public)
            dump(b/"private_audit_key.json",private)
            dump(tmp/"provisional_split_PRIVATE.json",{"scope":"UNAPPROVED_OUTCOME_BLIND_GROUPING_PROPOSAL",
              "source_archive_sha256":ARCH_SHA,"seed":SEED,"group_key":"subset-session",
              "calibration_groups":sorted(cal),"evaluation_groups":sorted(ev),
              "rows":[{**r,"proposed_role":"calibration" if r["group"] in cal else "evaluation","reference_audit":r["stem"] in chosen_stems} for r in rows],
              "biological_independence_verified":False,"roles_released":False})
            for i in (1,2):
                with (a/("reviewer_%d_blank.csv"%i)).open("x",newline="") as f:
                    w=csv.writer(f)
                    w.writerow(["review_id","reviewer_id","target_plant_unambiguous_yes_no","visible_leaf_instances","count_uncertain_yes_no","truncation_yes_no","occlusion_yes_no","mask_annotation_filename","eligible_for_visible_union_area_yes_no","eligible_for_visible_count_yes_no","notes"])
                    for r in public:w.writerow([r["review_id"]]+[""]*10)
            (a/"README.txt").write_text(
                "Independent reference review, Stage A (no predictions or published masks).\n"
                "CropAndWeedAndLeaf, DOI 10.5281/zenodo.20116408, CC BY-NC-SA 4.0.\n"
                "Martinko et al., ReLeaf, CVPR Workshops 2026.\n"
                "Reviewers work independently. Use opaque review IDs. Identify whether the target plant is unambiguous; do not guess when multiple plants are present.\n"
                "Annotate visible leaf instances of the target plant as polygons or masks at original resolution; record uncertainty, clipping and occlusion. Do not infer hidden leaves, total leaf area or physical area.\n"
                "For projected pixel area, provide actual instance annotations, not visual area guesses. Record the annotation filename in your CSV.\n"
                "Save and hash completed CSV and annotations before custodian opens Stage B. Record disagreements without altering original reviews.\n"
                "No model outputs or published labels may be shown during Stage A.\n"
                "These 46 crops are proposed calibration-only, not evaluation cases. Review does not establish evaluation-set reference quality.\n")
            (b/"README.txt").write_text(
                "CUSTODIAN ONLY: do not distribute before both Stage A reviews and annotations have been sealed.\n"
                "Original YOLO labels for audited calibration crops. Same dataset licence and attribution as Stage A.\n"
                "Compare independent annotations to published polygons using rasterised union, not upstream COCO bbox-derived area. No automatic gold adjudication.\n")
        import scipy
        stats={}
        for name,gs in (("calibration",cal),("evaluation",ev)):
            rs=[r for r in rows if r["group"] in gs]
            stats[name]={"groups":len(gs),"crops":len(rs),"parent_images":len({r["parent"] for r in rs}),
             "species":len({r["species"] for r in rs}),"species_crop_counts":dict(sorted(Counter(r["species"] for r in rs).items()))}
        receipt={"scope":"OUTCOME_BLIND_PROVISIONAL_REVIEW_PACK_NOT_RELEASE","script_sha256":sha(Path(__file__)),
          "archive_sha256":ARCH_SHA,"staging_sha256":STAGE_SHA,"scipy_version":scipy.__version__,
          "allocation":stats,"review_crops":46,"review_species":23,"review_distinct_sessions":len({r["group"] for r in chosen}),
          "review_cases_in_evaluation":0,"label_members_read_for_species_metadata":345,
          "raw_image_members_read_for_review":46,"evaluation_image_members_opened":0,
          "numerical_reference_outcomes_computed":False,"predictions_generated_or_opened":False,
          "biological_independence_verified":False,"protocol_approved":False,"roles_released":False,
          "gpu_calls":0,"provider_calls":0,
          "private_split_sha256":sha(tmp/"provisional_split_PRIVATE.json"),
          "stage_a_inventory_sha256":sha(a/"image_inventory.json"),
          "stage_b_key_sha256":sha(b/"private_audit_key.json")}
        dump(tmp/"receipt.json",receipt)
        os.rename(tmp,OUT)
    except BaseException:
        if tmp.exists():shutil.rmtree(tmp)
        raise
    print(json.dumps(receipt,indent=2))
    print("RECEIPT_SHA256="+sha(OUT/"receipt.json"))
    print("PHENOGUARD_REVIEW_PACK_READY=true")
if __name__=="__main__":main()
