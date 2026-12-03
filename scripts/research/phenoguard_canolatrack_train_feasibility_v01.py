"""CanolaTrack official training-only feasibility study, internal AI-assisted.
No RGB download, no validation labels/proposals, no provider calls.
Bounding-box footprint is NOT projected leaf area. Published annotation
agreement; detector training exposure likely. No independent test claim.
"""
from pathlib import Path,PurePosixPath
from collections import defaultdict,Counter
import csv,hashlib,json,math,os,re
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/_staging/external_source_metadata_v0.1/canolatrack_train_feasibility_v0.1"
REPO="shl-shawn/CanolaTrack"
SIDE=1200
ALPHA=.1
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def dump(p,x):
    with p.open("x") as f:json.dump(x,f,indent=2,allow_nan=False);f.write("\n")
def box(x,y,w,h):
    need(all(math.isfinite(v) for v in (x,y,w,h)) and w>0 and h>0,"invalid box")
    a,b,c,d=max(0,x),max(0,y),min(SIDE,x+w),min(SIDE,y+h)
    need(c>a and d>b,"box outside image")
    return (a,b,c,d)
def union(bs):
    xs=sorted({v for a,b,c,d in bs for v in (a,c)})
    area=0.
    for l,r in zip(xs,xs[1:]):
        ys=sorted((b,d) for a,b,c,d in bs if a<r and c>l)
        hi=-1.;total=0.
        for b,d in ys:
            total+=max(0,d-max(b,hi));hi=max(hi,d)
        area+=(r-l)*total
    return area/(SIDE*SIDE)
def measures(bs):return np.array([len(bs),union(bs)],float)
def conformal(x):
    x=np.sort(np.array(x,float))
    k=math.ceil((len(x)+1)*(1-ALPHA))
    need(1<=k<=len(x),"insufficient calibration")
    return float(x[k-1])
def selftest():
    need(abs(union([box(0,0,10,10),box(5,0,10,10)])*SIDE**2-150)<1e-10,"union overlap")
    need(np.allclose(measures([]),[0,0]),"empty boxes")
    need(conformal(list(range(20)))==18,"quantile test")
    print("CANOLA_FEASIBILITY_SELFTEST_PASS=true")
def main():
    os.umask(0o077);selftest()
    from huggingface_hub import HfApi,hf_hub_download
    need(not OUT.exists(),"preserve prior feasibility")
    need(not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY")),"credential guard")
    api=HfApi(token=False)
    info=api.dataset_info(REPO,token=False)
    rev=info.sha;need(re.fullmatch(r"[a-f0-9]{40}",rev) is not None,"revision")
    files=api.list_repo_files(REPO,repo_type="dataset",revision=rev,token=False)
    # Metadata only for validation. Never download validation files.
    train_gt={};train_frames=defaultdict(set);val_plants=set()
    for p in files:
        m=re.fullmatch(r"(?:CanolaTrack/)?(train|val)/([^/]+)/gt/gt\.txt",p)
        if m:
            if m[1]=="train":
                need(m[2] not in train_gt,"duplicate GT");train_gt[m[2]]=p
            else:val_plants.add(m[2])
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/img/(\d+)\.(?:jpg|jpeg|png)",p,re.I)
        if m:train_frames[m[1]].add(int(m[2]))
    print("SOURCE_REVISION="+rev,flush=True)
    print("TRAIN_GT_FILES="+str(len(train_gt))+" VAL_GT_FILES_METADATA_ONLY="+str(len(val_plants)),flush=True)
    need(len(train_gt)==147 and len(val_plants)==37 and not (set(train_gt)&val_plants),"official plant split differs from paper")
    need(set(train_frames)==set(train_gt) and all(len(v)>=2 for v in train_frames.values()),"train image inventory differs")
    proposal="proposals/det_db_train.json"
    need(proposal in files and "proposals/det_db_val.json" in files,"proposal inventory")
    OUT.mkdir(mode=0o700)
    source_hash={}
    def get(p):
        need(p==proposal or p in train_gt.values(),"train-only allowlist")
        f=Path(hf_hub_download(REPO,p,repo_type="dataset",revision=rev,token=False))
        source_hash[p]=sha(f);return f
    pred=defaultdict(dict)
    for k,lines in json.loads(get(proposal).read_text()).items():
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/(\d+)\.txt",k)
        need(m is not None and m[1] in train_gt and int(m[2]) in train_frames[m[1]],"unexpected proposal key: "+k)
        t=int(m[2]);need(t not in pred[m[1]] and isinstance(lines,list),"proposal structure")
        boxes=[]
        for line in lines:
            z=[float(v) for v in line.split(",")]
            need(len(z)==5 and math.isfinite(z[4]) and 0<=z[4]<=1,"proposal schema")
            boxes.append(box(*z[:4]))
        pred[m[1]][t]=boxes
    rows=[];missing=0;flags=Counter()
    for i,(plant,p) in enumerate(sorted(train_gt.items()),1):
        gt=defaultdict(list);ids=set()
        with get(p).open(newline="") as f:
            for z in csv.reader(f):
                if not z:continue
                need(len(z)>=6,"GT row")
                t,j=int(z[0]),int(z[1]);need(t in train_frames[plant] and (t,j) not in ids,"GT frame/ID drift")
                ids.add((t,j));gt[t].append(box(*map(float,z[2:6])))
                flags[",".join(z[6:])]+=1
        # Exactly first and last registered image, never choose by outcomes.
        t0,t1=min(train_frames[plant]),max(train_frames[plant])
        if t0 not in pred[plant] or t1 not in pred[plant] or t0 not in gt or t1 not in gt:
            missing+=1;rows.append({"plant":plant,"state":"UNSCOREABLE_ENDPOINT","frames":[t0,t1]});continue
        ref=np.array([measures(gt[t0]),measures(gt[t1])])
        est=np.array([measures(pred[plant][t0]),measures(pred[plant][t1])])
        rows.append({"plant":plant,"state":"SCOREABLE","frames":[t0,t1],"reference":ref.tolist(),"prediction":est.tolist()})
        if i%25==0:print("TRAIN_PLANTS_PROCESSED="+str(i)+"/147",flush=True)
    need(len(rows)==147,"train row count")
    # Hash rank ALL registered plants before scoring; no replacement.
    ranked=sorted(rows,key=lambda r:hashlib.sha256(("canola-feasibility-20261203:"+r["plant"]).encode()).hexdigest())
    split={"calibration":ranked[:100],"development_check":ranked[100:]}
    def arrays(part):
        rs=[r for r in part if r["state"]=="SCOREABLE"]
        y=np.array([r["reference"] for r in rs]);p=np.array([r["prediction"] for r in rs])
        need(len(rs)>0 and y.shape==p.shape==(len(rs),2,2),"pair inventory")
        return y,p
    yc,pc=arrays(split["calibration"]);yt,pt=arrays(split["development_check"])
    ec=pc-yc;et=pt-yt
    result={}
    for j,name in enumerate(("annotated_box_count","annotated_box_union_image_fraction")):
        dcal=ec[:,1,j]-ec[:,0,j];dtest=et[:,1,j]-et[:,0,j]
        # Paired direct contrast residual vs simultaneous endpoint max
        # calibration. Standard statistical comparators, NOT novel methods.
        qdelta=conformal(abs(dcal));qend=conformal(np.max(abs(ec[:,:,j]),axis=1))
        vd=abs(dtest)<=qdelta;ve=abs(dtest)<=2*qend
        truechange=yt[:,1,j]-yt[:,0,j];predchange=pt[:,1,j]-pt[:,0,j]
        result[name]={"calibration_scoreable":len(yc),"development_check_scoreable":len(yt),
          "direct_delta_interval_width":2*qdelta,"endpoint_propagated_interval_width":4*qend,
          "direct_delta_empirical_coverage":float(vd.mean()),"endpoint_propagated_empirical_coverage":float(ve.mean()),
          "endpoint_mae":float(abs(et[:,:,j]).mean()),"change_mae":float(abs(dtest).mean()),
          "change_sign_exact":int((np.sign(truechange)==np.sign(predchange)).sum())}
    out={"scope":"OFFICIAL_TRAIN_ONLY_FEASIBILITY_NOT_INDEPENDENT_EVALUATION",
        "revision":rev,"dataset":REPO,"source_hashes":source_hash,"script_sha256":sha(Path(__file__)),
        "train_plants":147,"val_plants_metadata_only":37,"unscoreable_endpoints":missing,"gt_trailing_fields":dict(flags),
        "results":result,"split":{k:[r["plant"] for r in rs] for k,rs in split.items()},"rows":rows,
        "validation_file_downloads":0,"rgb_downloads":0,"gpu_calls":0,"provider_calls":0,
        "limitations":["Official detector may have trained on these plants; strictly development feasibility.",
        "Bounding boxes measure annotated box union, not leaf area. 1200px image side assumed from published dataset description.",
        "Missing proposal entries and missing GT endpoints unscoreable, not treated as empty. No exclusions from registered denominator.",
        "Empirical coverage only; exchangeability and independent reference truth not established. No guarantee for future cases.",
        "Ordinary paired versus endpoint conformal residual calibration is not a novelty claim."]}
    dump(OUT/"receipt.json",out)
    print(json.dumps({k:v for k,v in out.items() if k not in ("rows","split","source_hashes")},indent=2))
    print("CANOLA_TRAIN_FEASIBILITY_SHA256="+sha(OUT/"receipt.json"))
    print("CANOLA_TRAIN_FEASIBILITY_COMPLETE=true")
if __name__=="__main__":main()
