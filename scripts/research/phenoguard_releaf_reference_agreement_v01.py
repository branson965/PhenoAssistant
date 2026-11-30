"""Internal AI-assisted analysis of blinded calibration reference reviews.
No evaluation data, prediction files, checkpoint loading or model fitting.
A local seal records integrity, NOT authenticated independent reviewer custody.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
from pycocotools import mask as mu

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/"data/_staging/external_source_metadata_v0.1/releaf_custodian_review_v0.2"
RECEIPT="adad71ffaa32a2e92f38d8f54adc7939c33e5d456db6e2511e8ebc5b56cc882f"
FIELDS=("review_id","reviewer_id","target_plant_unambiguous_yes_no","visible_leaf_instances",
        "count_uncertain_yes_no","truncation_yes_no","occlusion_yes_no","mask_annotation_filename",
        "eligible_for_visible_union_area_yes_no","eligible_for_visible_count_yes_no","notes")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p,h):
    need(sha(p)==h,"hash drift: "+str(p))
    return json.loads(p.read_text())
def write(p,obj):
    with p.open("x") as f:json.dump(obj,f,sort_keys=True,indent=2,allow_nan=False);f.write("\n")
    print(str(p)+" SHA256="+sha(p))
def yn(x):
    need(x in ("yes","no"),"use yes or no")
    return x=="yes"
def index(rows,key):
    out={}
    for r in rows:
        k=r[key];need(k not in out,"duplicate "+key);out[k]=r
    return out
def inventory():
    rec=read(BASE/"receipt.json",RECEIPT)
    a=BASE/"stage_a_blind"
    rows=index(read(a/"image_inventory.json",rec["stage_a_inventory_sha256"]),"review_id")
    need(len(rows)==40,"review inventory drift")
    for i,r in rows.items():
        f=a/"images"/r["image_file"]
        need(f.name==r["image_file"] and f.stem==i and not f.is_symlink() and sha(f)==r["image_sha256"],"image binding drift")
        with Image.open(f) as im:
            need(im.getexif().get(274,1)==1,"orientation requires manual review")
            r["dimensions"]=list(im.size)
    return rec,rows
def polygon_rle(poly,h,w):
    need(isinstance(poly,list) and len(poly)>=6 and len(poly)%2==0,"invalid polygon")
    p=np.asarray(poly,dtype=float)
    need(np.isfinite(p).all() and np.all((p[::2]>=0)&(p[::2]<=w)) and np.all((p[1::2]>=0)&(p[1::2]<=h)),"polygon outside image")
    return mu.frPyObjects([p.tolist()],h,w)[0]
def segmentation(seg,h,w):
    if isinstance(seg,list):
        need(bool(seg),"missing polygon")
        rle=mu.merge([polygon_rle(p,h,w) for p in seg])
    elif isinstance(seg,dict):
        need(seg.get("size")==[h,w],"RLE size mismatch")
        c=seg["counts"]
        if isinstance(c,list):
            need(all(type(v)==int and v>=0 for v in c) and sum(c)==h*w,"invalid RLE extents")
            rle=mu.frPyObjects(seg,h,w)
        else:
            need(isinstance(c,str),"invalid RLE counts")
            rle={"size":[h,w],"counts":c.encode("ascii")}
    else:raise ValueError("unsupported segmentation")
    # Check compressed run extents before calling C decoder.
    raw=rle["counts"]
    need(isinstance(raw,bytes),"unexpected compressed RLE")
    runs=[];i=0
    while i<len(raw):
        x=0;k=0
        while True:
            need(i<len(raw) and k<8,"malformed RLE")
            c=raw[i]-48;i+=1
            need(0<=c<=63,"invalid RLE byte")
            x|=(c&31)<<(5*k);k+=1
            if not c&32:
                if c&16:x|=-1<<(5*k)
                break
        if len(runs)>2:x+=runs[-2]
        need(x>=0,"negative RLE run");runs.append(x)
        need(len(runs)<=h*w+1,"too many runs")
    need(sum(runs)==h*w,"RLE extent mismatch")
    m=mu.decode(rle)
    need(m.shape==(h,w) and np.isin(m,[0,1]).all() and m.any(),"empty or invalid instance mask")
    return m.astype(bool)
def union_of(instances,h,w):
    u=np.zeros((h,w),bool)
    for seg in instances:u|=segmentation(seg,h,w)
    return {"count":len(instances),"area":int(u.sum()),"mask":u}
def published(path,h,w,species):
    polys=[]
    for line in path.read_text().splitlines():
        if not line.strip():continue
        v=line.split();need(v[0]==str(species) and len(v)>=7 and len(v)%2==1,"invalid published polygon")
        xy=np.asarray(v[1:],float)
        need(np.isfinite(xy).all() and np.all((xy>=0)&(xy<=1)),"invalid normalized geometry")
        xy[::2]*=w;xy[1::2]*=h
        polys.append([xy.tolist()])
    return union_of(polys,h,w)
def reviewer(folder,images):
    c=folder/"review.csv";j=folder/"instances.json"
    need(c.is_file() and j.is_file() and not c.is_symlink() and not j.is_symlink(),"missing reviewer inputs")
    with c.open(newline="",encoding="utf-8-sig") as f:
        rd=csv.DictReader(f);need(tuple(rd.fieldnames)==FIELDS,"CSV schema mismatch")
        rows=index(list(rd),"review_id")
    need(set(rows)==set(images),"incomplete review inventory")
    ids={r["reviewer_id"].strip() for r in rows.values()}
    need(len(ids)==1 and "" not in ids,"reviewer ID missing/inconsistent")
    doc=json.loads(j.read_text())
    cats=index(doc["categories"],"id")
    need(len(cats)==1 and next(iter(cats.values()))["name"].lower()=="leaf","use one category named leaf")
    ims=index(doc["images"],"id")
    filenames=index([dict(v,basename=Path(v["file_name"]).name) for v in ims.values()],"basename")
    name_to_id={r["image_file"]:i for i,r in images.items()}
    need(set(filenames)<=set(name_to_id),"unknown annotation image")
    ann=defaultdict(list);seen=set()
    for a in doc["annotations"]:
        need(a["id"] not in seen and a["image_id"] in ims and a["category_id"] in cats and a.get("iscrowd",0)==0,"invalid annotation ID/category/crowd")
        seen.add(a["id"]);ann[a["image_id"]].append(a["segmentation"])
    outputs={}
    for i,r in rows.items():
        need(None not in r and all(v is not None for v in r.values()),"malformed review CSV")
        target=yn(r["target_plant_unambiguous_yes_no"]);uncertain=yn(r["count_uncertain_yes_no"])
        ae=yn(r["eligible_for_visible_union_area_yes_no"]);ce=yn(r["eligible_for_visible_count_yes_no"])
        trunc=yn(r["truncation_yes_no"]);occ=yn(r["occlusion_yes_no"])
        need(target or not (ae or ce),"ambiguous target cannot be eligible")
        need(not (ce and uncertain),"uncertain count cannot be eligible")
        need((ae and ce) or r["notes"].strip(),"ineligible quantity requires explanation")
        w,h=images[i]["dimensions"];im=filenames.get(images[i]["image_file"])
        geom=None
        if ae or ce:
            need(im is not None and r["mask_annotation_filename"]=="instances.json","eligible row requires COCO entry")
        if im is not None:
            need((im["width"],im["height"])==(w,h),"annotation geometry mismatch")
            geom=union_of(ann[im["id"]],h,w)
        if ce:
            need(r["visible_leaf_instances"].isdigit() and int(r["visible_leaf_instances"])==geom["count"],"CSV and annotation count disagree")
        outputs[i]={"area_eligible":ae,"count_eligible":ce,"target_unambiguous":target,"truncated":trunc,"occluded":occ,"count_uncertain":uncertain,"geometry":geom}
    return next(iter(ids)),outputs,{"csv_sha256":sha(c),"coco_sha256":sha(j)}
def pair(a,b,ae,ce):
    out={"area_comparable":bool(ae),"count_comparable":bool(ce)}
    if ae:
        x,y=a["area"],b["area"];den=x+y
        u=int(np.logical_or(a["mask"],b["mask"]).sum())
        out.update(area_abs_difference_px=abs(x-y),area_symmetric_relative_difference=2*abs(x-y)/den if den else 0.,
                   union_iou=int(np.logical_and(a["mask"],b["mask"]).sum())/u if u else 1.)
    if ce:out["count_abs_difference"]=abs(a["count"]-b["count"])
    return out
def summary(rows):
    keys=("area_abs_difference_px","area_symmetric_relative_difference","union_iou","count_abs_difference")
    out={"registered":len(rows)}
    for k in keys:
        vals=[r[k] for r in rows if k in r]
        out[k]={"comparable":len(vals),"mean":float(np.mean(vals)) if vals else None,
                "median":float(np.median(vals)) if vals else None,
                "max":float(np.max(vals)) if vals else None}
    return out
def selftest():
    a=union_of([[[0,0,5,0,5,5,0,5]]],10,10)
    b=union_of([[[2,0,7,0,7,5,2,5]]],10,10)
    p=pair(a,b,True,True)
    need(a["area"]==b["area"]==25 and p["count_abs_difference"]==0 and abs(p["union_iou"]-3/7)<1e-12,"polygon arithmetic")
    z=union_of([],10,10);need(pair(z,z,True,True)["union_iou"]==1,"empty convention")
    encoded=mu.encode(np.asfortranarray(a["mask"].astype(np.uint8)))
    need(np.array_equal(segmentation({"size":[10,10],"counts":encoded["counts"].decode()},10,10),a["mask"]),"RLE replay")
    try:segmentation({"size":[10,10],"counts":[99]},10,10)
    except ValueError:pass
    else:raise AssertionError("invalid RLE accepted")
    print("REFERENCE_COMPARISON_SELFTEST_PASS=true")
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("selftest","seal","compare"))
    p.add_argument("--reviewer1",type=Path);p.add_argument("--reviewer2",type=Path)
    p.add_argument("--seal",type=Path);p.add_argument("--seal-sha");p.add_argument("--out",type=Path)
    a=p.parse_args();selftest()
    if a.mode=="selftest":return
    rec,images=inventory()
    n1,r1,h1=reviewer(a.reviewer1,images);n2,r2,h2=reviewer(a.reviewer2,images)
    need(n1!=n2,"distinct reviewer IDs required")
    seal={"scope":"LOCAL_REVIEW_INTEGRITY_SEAL_NOT_AUTHENTICATION","review_pack_sha256":RECEIPT,
          "script_sha256":sha(Path(__file__)),"reviewers":[{"id":n1,**h1},{"id":n2,**h2}],
          "registered_per_reviewer":40}
    if a.mode=="seal":
        write(a.seal,seal);print("REVIEW_INTEGRITY_SEAL_READY=true");return
    need(read(a.seal,a.seal_sha)==seal,"reviewer seal mismatch")
    b=BASE/"stage_b_custodian_only"
    key=index(read(b/"private_audit_key.json",rec["stage_b_key_sha256"]),"review_id")
    need(set(key)==set(images),"private inventory mismatch")
    split=read(BASE/"provisional_split_PRIVATE.json",rec["private_split_sha256"])
    s=index(split["rows"],"stem")
    rows=[]
    for i in sorted(images):
        k=key[i];need(k["image_sha256"]==images[i]["image_sha256"] and s[k["stem"]]["reference_audit"] and s[k["stem"]]["proposed_role"]=="calibration","not calibration audit")
        w,h=images[i]["dimensions"];lab=b/"published_labels"/(i+".txt")
        need(sha(lab)==k["published_label_sha256"],"published label drift")
        # Published geometry failures remain registered; no silent exclusion.
        ref=None;err=None
        try:ref=published(lab,h,w,k["species"])
        except (ValueError,TypeError,RuntimeError) as e:err=str(e)
        x,y=r1[i],r2[i]
        row={"review_id":i,"species":k["species"],"group":k["group"],
             "published_geometry_failure":err,
             "reviewer1_flags":{k:v for k,v in x.items() if k!="geometry"},
             "reviewer2_flags":{k:v for k,v in y.items() if k!="geometry"},
             "reviewer1_vs_reviewer2":pair(x["geometry"],y["geometry"],x["area_eligible"] and y["area_eligible"],x["count_eligible"] and y["count_eligible"])}
        for name,r in (("reviewer1",x),("reviewer2",y)):
            row[name+"_vs_published"]=pair(r["geometry"],ref,r["area_eligible"] and ref is not None,r["count_eligible"] and ref is not None)
        rows.append(row)
    names=("reviewer1_vs_reviewer2","reviewer1_vs_published","reviewer2_vs_published")
    result={"scope":"CALIBRATION_REFERENCE_AGREEMENT_DESCRIPTIVE_ONLY","review_pack_sha256":RECEIPT,
            "review_seal_sha256":a.seal_sha,"script_sha256":sha(Path(__file__)),"registered_crops":40,
            "published_geometry_failures":sum(r["published_geometry_failure"] is not None for r in rows),
            "summary":{n:summary([r[n] for r in rows]) for n in names},
            "eligibility":{n:{k:sum(r[n+"_flags"][k] for r in rows) for k in ("area_eligible","count_eligible","target_unambiguous","truncated","occluded","count_uncertain")} for n in ("reviewer1","reviewer2")},
            "rows":rows,"gold_adjudicated":False,"evaluation_access":False,"provider_calls":0,"gpu_calls":0,
            "limitations":["Agreement, not independently adjudicated ground truth.","Calibration-only sample; three singleton species unreviewed.","Crop and session dependence; summaries are descriptive.","No biological tolerance inferred or selected."]}
    write(a.out,result);print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2))
    print("REFERENCE_AGREEMENT_REPORT_COMPLETE=true")
if __name__=="__main__":main()
