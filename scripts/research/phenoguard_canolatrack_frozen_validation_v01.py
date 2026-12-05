"""Frozen CanolaTrack validation replay. Internal AI-assisted research code.
No fitting on validation, no RGB downloads, no model calls. Official
validation proposals may have upstream model-selection exposure.
Run prepare first, then evaluate with explicit author acknowledgement.
"""
from pathlib import Path
from collections import defaultdict
import argparse,csv,hashlib,json,math,os,re,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_canolatrack_train_feasibility_v01 as dev
TRAIN_SHA="326cceb23372a4d8e260979f378ae9555b82d704cee55432a0c1bbcc6d5b3461"
DEV_SHA="8cd91ae0bb2c57bcc136c36c6979fc57db6c125ed036d9dd2c75402c7ea5fc56"
REV="fbd27d90d23e0a7fa562f7af5b6f54af1976dd08"
OUT=dev.OUT.parent/"canolatrack_frozen_validation_v0.1"
PLAN=OUT/"plan.json"
PROPOSAL="proposals/det_db_val.json"
need,sha,dump=dev.need,dev.sha,dev.dump
NAMES=("annotated_box_count","annotated_box_union_image_fraction")
def read(p,h):
    need(sha(p)==h,"hash drift: "+p.name)
    return json.loads(p.read_text())
def metadata():
    from huggingface_hub import HfApi
    files=HfApi(token=False).list_repo_files(dev.REPO,repo_type="dataset",revision=REV,token=False)
    gt={};frames=defaultdict(set);train=set()
    for p in files:
        m=re.fullmatch(r"(?:CanolaTrack/)?(train|val)/([^/]+)/gt/gt\.txt",p)
        if m:
            if m[1]=="train":train.add(m[2])
            else:
                need(m[2] not in gt,"duplicate GT")
                gt[m[2]]=p
        m=re.fullmatch(r"(?:CanolaTrack/)?val/([^/]+)/img/(\d+)\.(?:jpg|jpeg|png)",p,re.I)
        if m:frames[m[1]].add(int(m[2]))
    need(len(train)==147 and len(gt)==37 and not set(gt)&train and set(frames)==set(gt) and all(len(v)>=2 for v in frames.values()),"split drift")
    need(PROPOSAL in files,"proposal missing")
    return gt,frames,train
def make_plan():
    need(sha(Path(dev.__file__))==DEV_SHA,"training code drift")
    t=read(dev.OUT/"receipt.json",TRAIN_SHA)
    need(t["revision"]==REV and t["validation_file_downloads"]==0 and t["train_plants"]==147,"training scope drift")
    by={r["plant"]:r for r in t["rows"]}
    ids=t["split"]["calibration"]
    need(len(ids)==100 and len(set(ids))==100 and all(by[i]["state"]=="SCOREABLE" for i in ids),"calibration inventory")
    yc=np.array([by[i]["reference"] for i in ids]);pc=np.array([by[i]["prediction"] for i in ids])
    ec=pc-yc
    qs={}
    for j,k in enumerate(NAMES):
        a=dev.conformal(abs(ec[:,1,j]-ec[:,0,j]));b=dev.conformal(np.max(abs(ec[:,:,j]),axis=1))
        need(abs(2*a-t["results"][k]["direct_delta_interval_width"])<1e-12 and abs(4*b-t["results"][k]["endpoint_propagated_interval_width"])<1e-12,"calibration replay mismatch")
        qs[k]={"direct_radius":a,"endpoint_propagated_radius":2*b}
    gt,frames,train=metadata()
    need(set(by)==train,"official training inventory drift")
    return {"scope":"FROZEN_OFFICIAL_VALIDATION_PUBLISHED_ANNOTATION_AGREEMENT",
        "revision":REV,"training_receipt_sha256":TRAIN_SHA,"script_sha256":sha(Path(__file__)),
        "calibration_plants":100,"registered_validation":37,"alpha":.1,"radii":qs,
        "primary":"annotated_box_count","secondary":"annotated_box_union_image_fraction",
        "selection_note":"Count selected primary after development results, before accessing official validation files.",
        "criteria":{"primary_registered_coverage_min":.9,"primary_width_reduction_min":.25},
        "rows":[{"plant":i,"gt":gt[i],"frames":sorted(frames[i])} for i in sorted(gt)],
        "proposal":PROPOSAL,"validation_files_opened_during_prepare":0,
        "limitations":["Published annotations and released detector proposals; upstream validation-based model selection not excluded.",
        "No exchangeability guarantee; 37 plants yield imprecise empirical coverage. Shared acquisition may induce dependence.",
        "Both methods conventional. Footprint assumes 1200x1200 source coordinates; not leaf area.",
        "Missing endpoints unscoreable; all registered plants retained; report scoreable coverage and registered coverage separately."]}
def prepare():
    p=make_plan()
    OUT.mkdir(mode=0o700,exist_ok=True)
    if PLAN.exists():need(json.loads(PLAN.read_text())==p,"existing plan drift")
    else:dump(PLAN,p)
    print(json.dumps({k:v for k,v in p.items() if k!="rows"},indent=2))
    print("CANOLA_VALIDATION_PLAN_SHA256="+sha(PLAN))
    print("CANOLA_VALIDATION_METADATA_READY=true")
def wilson(k,n):
    if not n:return None
    z=1.959963984540054;p=k/n;den=1+z*z/n
    c=(p+z*z/(2*n))/den;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,c-h),min(1,c+h)]
def evaluate(h,author):
    from huggingface_hub import hf_hub_download
    need(author and author.strip(),"explicit author name required")
    p=read(PLAN,h);need(p==make_plan(),"plan drift")
    dest=OUT/"evaluation";need(not dest.exists(),"preserve previous evaluation")
    dest.mkdir(mode=0o700)
    dump(dest/"author_release.json",{"author":author,"plan_sha256":h,"scope":p["scope"],
       "approved_published_agreement_only":True,"upstream_validation_exposure_unresolved":True})
    by={r["plant"]:r for r in p["rows"]};source_hash={}
    def get(path):
        need(path==PROPOSAL or path in {v["gt"] for v in by.values()},"validation allowlist")
        f=Path(hf_hub_download(dev.REPO,path,repo_type="dataset",revision=REV,token=False))
        source_hash[path]=sha(f);return f
    pred=defaultdict(dict)
    for k,lines in json.loads(get(PROPOSAL).read_text()).items():
        m=re.fullmatch(r"(?:CanolaTrack/)?val/([^/]+)/(\d+)\.txt",k)
        need(m is not None and m[1] in by and int(m[2]) in by[m[1]]["frames"],"unexpected validation proposal key")
        t=int(m[2]);need(t not in pred[m[1]] and isinstance(lines,list),"proposal inventory")
        boxes=[]
        for line in lines:
            z=[float(v) for v in line.split(",")]
            need(len(z)==5 and math.isfinite(z[4]) and 0<=z[4]<=1,"proposal schema")
            boxes.append(dev.box(*z[:4]))
        pred[m[1]][t]=boxes
    # Prediction artifact written BEFORE reading any validation GT.
    frozen=[]
    for plant,r in sorted(by.items()):
        t0,t1=r["frames"][0],r["frames"][-1]
        pred_ok=t0 in pred[plant] and t1 in pred[plant]
        frozen.append({"plant":plant,"frames":[t0,t1],"prediction":np.array([dev.measures(pred[plant][t0]),dev.measures(pred[plant][t1])]).tolist() if pred_ok else None})
    dump(dest/"predictions.json",{"plan_sha256":h,"proposal_sha256":source_hash[PROPOSAL],"rows":frozen,"gt_files_opened":0})
    print("CANOLA_VALIDATION_PREDICTIONS_SHA256="+sha(dest/"predictions.json"),flush=True)
    rows=[]
    for row in frozen:
        plant=row["plant"];gt=defaultdict(list);ids=set()
        with get(by[plant]["gt"]).open(newline="") as f:
            for z in csv.reader(f):
                if not z:continue
                need(len(z)>=6,"GT row")
                t,j=int(z[0]),int(z[1])
                need(t in by[plant]["frames"] and (t,j) not in ids,"GT inventory")
                ids.add((t,j));gt[t].append(dev.box(*map(float,z[2:6])))
        a,b=row["frames"]
        ok=row["prediction"] is not None and a in gt and b in gt
        rows.append({**row,"state":"SCOREABLE" if ok else "UNSCOREABLE_ENDPOINT",
          "reference":np.array([dev.measures(gt[a]),dev.measures(gt[b])]).tolist() if ok else None})
    rs=[r for r in rows if r["state"]=="SCOREABLE"];n=len(rs);need(n>0,"no scoreable plants")
    y=np.array([r["reference"] for r in rs]);a=np.array([r["prediction"] for r in rs])
    err=a-y;delta=err[:,1,:]-err[:,0,:];out={}
    for j,k in enumerate(NAMES):
        q=p["radii"][k];d=abs(delta[:,j])<=q["direct_radius"];e=abs(delta[:,j])<=q["endpoint_propagated_radius"]
        nd,ne=int(d.sum()),int(e.sum());width=1-q["direct_radius"]/q["endpoint_propagated_radius"] if q["endpoint_propagated_radius"]>0 else None
        out[k]={"registered":37,"scoreable":n,"direct_covered":nd,"endpoint_covered":ne,
          "direct_coverage_scoreable":nd/n,"endpoint_coverage_scoreable":ne/n,
          "direct_covered_fraction_registered":nd/37,"endpoint_covered_fraction_registered":ne/37,
          "direct_coverage_wilson95_scoreable_descriptive":wilson(nd,n),"endpoint_coverage_wilson95_scoreable_descriptive":wilson(ne,n),
          "direct_width":2*q["direct_radius"],"endpoint_width":2*q["endpoint_propagated_radius"],"width_reduction":width,
          "both_covered":int((d&e).sum()),"direct_only":int((d&~e).sum()),"endpoint_only":int((~d&e).sum()),"neither":int((~d&~e).sum()),
          "endpoint_mae":float(abs(err[:,:,j]).mean()),"change_mae":float(abs(delta[:,j]).mean()),
          "change_sign_exact":int((np.sign(y[:,1,j]-y[:,0,j])==np.sign(a[:,1,j]-a[:,0,j])).sum())}
    primary=out[NAMES[0]]
    gate=primary["direct_covered_fraction_registered"]>=.9 and primary["width_reduction"] is not None and primary["width_reduction"]>=.25
    result={"scope":p["scope"],"plan_sha256":h,"release_sha256":sha(dest/"author_release.json"),
       "predictions_sha256":sha(dest/"predictions.json"),"source_hashes":source_hash,"results":out,"rows":rows,
       "primary_descriptive_gate_pass":gate,"limitations":p["limitations"],"rgb_downloads":0,"gpu_calls":0,"provider_calls":0}
    dump(dest/"score.json",result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("rows","source_hashes")},indent=2))
    print("CANOLA_VALIDATION_SCORE_SHA256="+sha(dest/"score.json"))
    print("CANOLA_FROZEN_VALIDATION_COMPLETE=true")
if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","evaluate"));p.add_argument("--plan-sha");p.add_argument("--author");a=p.parse_args()
    need(not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY")),"credential guard")
    dev.selftest();need(wilson(0,37)[0]==0 and wilson(37,37)[1]>0.99999,"Wilson selftest")
    if a.mode=="prepare":prepare()
    else:evaluate(a.plan_sha,a.author)
