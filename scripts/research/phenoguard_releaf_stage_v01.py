"""Stage publicly licensed ReLeaf source and reference checkpoint, without
opening image/annotation members or executing third-party code/checkpoints.
Internal research preparation only, not evaluation approval.
"""
from __future__ import annotations
import hashlib
import importlib.metadata
import json
import os
import re
import stat
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/_staging/external_source_metadata_v0.1"
META_SHA="fdad03497ea9b67c6337b6bfaf3d2fcb08438e20faa6bffc6bd5c36549df070e"
ZIP_NAME="CropAndWeedAndLeaf.zip"
ZIP_MD5="5babbf8306eccb5d894a0b33a15b85af"
WEIGHT="releaf-yolo26m-768.pt"
WEIGHT_SHA="b0b3ae14c42d0789ee2709e536bf9721cfba4d7c54f5d42bdc572ef36d328cc9"
CODE_REV="42023f20e05b98a844c0d3abd24c121f1e73661d"

def digest(p,algorithm="sha256"):
    h=hashlib.new(algorithm)
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def stage(url,p,size,expected,algorithm):
    def verify(q):
        if q.stat().st_size!=size or digest(q,algorithm)!=expected:
            raise ValueError("download bytes differ from published pin: "+str(q))
    if p.exists():
        verify(p);return
    tmp=p.with_name(p.name+".partial")
    if tmp.exists():raise FileExistsError(tmp)
    try:
        subprocess.run(["curl","--fail","--location","--retry","2","--connect-timeout","15","--max-time","300","--output",str(tmp),url],check=True)
        verify(tmp)
        # Never overwrite existing immutable source.
        os.link(tmp,p)
    finally:
        if tmp.exists():tmp.unlink()

def inventory(p):
    images={};labels={};other=[];names=set()
    with ZipFile(p) as z:
        for x in z.infolist():
            n=PurePosixPath(x.filename)
            if n.is_absolute() or ".." in n.parts or "\\" in x.filename or x.filename in names or stat.S_ISLNK(x.external_attr>>16):
                raise ValueError("unsafe/duplicate archive member")
            names.add(x.filename)
            if x.is_dir():continue
            if len(n.parts)>=2 and n.parts[-2]=="images" and n.suffix.lower() in {".jpg",".jpeg",".png"}:
                d=images
            elif len(n.parts)>=2 and n.parts[-2]=="labels" and n.suffix.lower()==".txt":
                d=labels
            else:
                other.append(x.filename);continue
            if n.stem in d:raise ValueError("duplicate image/label stem")
            d[n.stem]=x
    if not images or set(images)!=set(labels):raise ValueError("archive metadata pairing differs")
    sessions=Counter();parents=Counter()
    for stem in images:
        m=re.fullmatch(r"([A-Za-z0-9_]+)-(\d+)-(\d+)-(\d+)",stem)
        if not m:raise ValueError("unexpected image ID format: "+stem)
        subset,session,img,row=m.groups()
        sessions[(subset,session)]+=1
        parents[(subset,session,img)]+=1
    return {"paired_crops":len(images),"unique_parent_images":len(parents),
            "unique_subset_session_pairs":len(sessions),
            "max_crops_per_parent_image":max(parents.values()),
            "max_crops_per_subset_session":max(sessions.values()),
            "other_member_count":len(other),
            "other_member_suffix_histogram":dict(sorted(Counter(PurePosixPath(s).suffix for s in other).items())),
            "biological_independence_verified":False,"species_counts_verified":False,
            "image_members_opened":False,"label_members_opened":False}

def main():
    os.umask(0o077)
    meta=OUT/"releaf_record.json"
    if digest(meta)!=META_SHA:raise ValueError("Zenodo metadata drift")
    d=json.loads(meta.read_text());m=d["metadata"]
    if str(d["id"])!="20116408" or m["doi"]!="10.5281/zenodo.20116408" or m["license"]["id"]!="cc-by-nc-sa-4.0" or m["access_right"]!="open":
        raise ValueError("source licence/identity drift")
    files=[f for f in d["files"] if f["key"]==ZIP_NAME]
    if len(files)!=1 or files[0]["size"]!=21207370 or files[0]["checksum"]!="md5:"+ZIP_MD5:raise ValueError("archive pin drift")
    stage("https://zenodo.org/records/20116408/files/"+ZIP_NAME,OUT/ZIP_NAME,21207370,ZIP_MD5,"md5")
    stage("https://github.com/cropandweed/releaf/releases/download/v1.0.0/"+WEIGHT,OUT/WEIGHT,54501297,WEIGHT_SHA,"sha256")
    inv=inventory(OUT/ZIP_NAME)
    env={}
    for package in ("torch","torchvision","ultralytics","numpy","Pillow","opencv-python","pycocotools"):
        try:env[package]=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:env[package]=None
    obj={"scope":"PUBLIC_EXTERNAL_SOURCE_STAGING_ONLY","dataset_doi":m["doi"],
         "dataset_license":m["license"]["id"],"metadata_sha256":META_SHA,
         "archive_md5":ZIP_MD5,"archive_sha256":digest(OUT/ZIP_NAME),
         "reference_model_sha256":WEIGHT_SHA,"reference_model_release":"v1.0.0",
         "reference_code_revision":CODE_REV,"inventory":inv,"local_package_versions":env,
         "model_loaded":False,"candidate_roles_assigned":False,"prospective_release_approved":False,
         "checkpoint_independence_cleared":False,"gpu_calls":0,"provider_calls":0}
    p=OUT/"releaf_staging_receipt_v0.1.json"
    payload=json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n"
    if p.exists():
        if p.read_text()!=payload:raise ValueError("existing receipt differs")
    else:
        with p.open("x") as f:f.write(payload)
    print(payload,end="")
    print("RECEIPT_SHA256="+digest(p))
    print("PHENOGUARD_RELEAF_STAGING_PASS=true")

if __name__=="__main__":main()
