"""Fixed calibration-only ReLeaf experiment. Internal AI-assisted research code.
Published annotation agreement, not independent biological validation.
No evaluation image/label bytes, human review outputs, provider calls or tuning.
"""
from __future__ import annotations
import argparse, hashlib, io, json, os, subprocess, sys, time, tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_releaf_smoke_v01 as q
from scripts.research import verify_phenoguard_method_freeze as freeze
ST=ROOT/"data/_staging/external_source_metadata_v0.1"
BASE=ST/"releaf_custodian_review_v0.2"
OUT=ST/"releaf_calibration_benchmark_v0.1"
ARCH=ST/"CropAndWeedAndLeaf.zip"
ARCH_SHA="7139da05bd781e2f615462cf1fbe00d2a1a6dd39e3ee558431f1f6828fae4424"
REVIEW_SHA="adad71ffaa32a2e92f38d8f54adc7939c33e5d456db6e2511e8ebc5b56cc882f"
SPLIT_SHA="060327dd3cfabacd606228c311d83ce7987b2336bf8ea6501baabac85420067f"
SMOKE_SHA="7b0464d1b9b54d589cc79a323a70f5cdfff150300c6b7cf473c250a29cdd7073"
SCORER_SHA="466dfa120f0c1e0ad39eb83fc2d49e592f9a2487cc28345f646a12b6b5002101"
FEATURES=["score_mean","score_min","area_fraction","log1p_count","excess_area_fraction","empty_prediction"]
TOL=np.array([.1,2.])
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return q.sha(p)
def read(p,h):
    need(sha(p)==h,"hash drift: "+str(p));return json.loads(p.read_text())
def write(p,v):q.write(p,v)
def stable(x):return hashlib.sha256(("cal-v01-20261130:"+str(x)).encode()).hexdigest()
def guard():
    need(freeze.verify_manifest()==(22,"25a6865458f29d5a91000de0cbca3dea8c1773cca8701af5f50f155205a6a294"),"freeze drift")
    need(sha(ARCH)==ARCH_SHA,"archive drift")
    r=read(BASE/"receipt.json",REVIEW_SHA)
    need(r["private_split_sha256"]==SPLIT_SHA and r["review_cases_in_evaluation"]==0 and not r["roles_released"],"review pack mismatch")
    s=read(BASE/"provisional_split_PRIVATE.json",SPLIT_SHA)
    cal=set(s["calibration_groups"]);ev=set(s["evaluation_groups"])
    need(len(cal)==60 and len(ev)==113 and not cal&ev,"group split drift")
    rows=s["rows"];need(len(rows)==345 and len({r["stem"] for r in rows})==345,"crop inventory drift")
    selected=[r for r in rows if r["proposed_role"]=="calibration"]
    need(len(selected)==100 and {r["group"] for r in selected}==cal and all(r["group"] in ev for r in rows if r["proposed_role"]=="evaluation"),"role drift")
    need(not {r["parent"] for r in selected}&{r["parent"] for r in rows if r["proposed_role"]=="evaluation"},"parent leakage")
    return sorted(selected,key=lambda r:r["stem"])
def members(z):
    im={};lab={}
    for x in z.infolist():
        p=PurePosixPath(x.filename)
        if x.is_dir() or len(p.parts)<2:continue
        if p.parts[-2]=="images" and p.suffix.lower() in (".png",".jpg",".jpeg"):d=im
        elif p.parts[-2]=="labels" and p.suffix.lower()==".txt":d=lab
        else:continue
        need(p.stem not in d,"duplicate member");d[p.stem]=x
    need(len(im)==345 and set(im)==set(lab),"source pairing drift")
    return im,lab
def make_plan():
    rows=guard();OUT.mkdir(mode=0o700,exist_ok=True)
    # Species is not exposed in the prediction plan. Source labels are not opened.
    items=[{"id":"C%03d"%(i+1),"stem":r["stem"],"group":r["group"]} for i,r in enumerate(rows)]
    p={"scope":"PROVISIONAL_CALIBRATION_ONLY_PUBLISHED_LABEL_AGREEMENT",
       "split_sha256":SPLIT_SHA,"script_sha256":sha(Path(__file__)),"archive_sha256":ARCH_SHA,"rows":items,
       "registered":100,"evaluation_access":False,"protocol_approved":False}
    dest=OUT/"plan.json"
    if dest.exists():need(json.loads(dest.read_text())==p,"plan differs")
    else:write(dest,p)
    print("PLAN_SHA256="+sha(dest));print("CALIBRATION_PLAN_PASS=true")
def checked_plan(h):
    rows=guard();p=read(OUT/"plan.json",h)
    expected=[{"id":"C%03d"%(i+1),"stem":r["stem"],"group":r["group"]} for i,r in enumerate(rows)]
    need(p["rows"]==expected and p["script_sha256"]==sha(Path(__file__)) and p["split_sha256"]==SPLIT_SHA,"plan mismatch")
    return p,rows
def infer(h):
    import torch,ultralytics
    from ultralytics import YOLO,settings
    from PIL import Image
    p,_=checked_plan(h)
    s=read(q.OUT/"receipt.json",SMOKE_SHA)
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available() and os.environ.get("YOLO_OFFLINE")=="true" and os.environ.get("HF_HUB_OFFLINE")=="1" and not any(os.environ.get(k) for k in ("OPENROUTER_API_KEY","OPENAI_API_KEY","HF_TOKEN","WANDB_API_KEY")),"execution guard")
    need(sha(q.WEIGHTS)==q.WEIGHT_SHA and ultralytics.__version__==s["ultralytics"] and torch.__version__==s["torch"],"runtime drift")
    pkg=subprocess.check_output([sys.executable,"-m","pip","freeze"])
    need(hashlib.sha256(pkg).hexdigest()==s["package_freeze_sha256"],"package drift")
    cfg=s["config"];need(cfg=={"imgsz":768,"conf":.3,"iou":.7,"retina_masks":True,"device":0,"verbose":False,"save":False,"half":False},"configuration drift")
    dest=OUT/"inference";need(not dest.exists(),"preserve prior inference")
    settings.update({"sync":False});model=YOLO(str(q.WEIGHTS),task="segment")
    need(model.task=="segment","model task");dest.mkdir(mode=0o700)
    terminals=[]
    with ZipFile(ARCH) as z:
        ims,_=members(z)
        for c in p["rows"]:
            row={"id":c["id"],"state":"FAILED"};start=time.monotonic()
            try:
                raw=z.read(ims[c["stem"]]);row["image_sha256"]=hashlib.sha256(raw).hexdigest()
                with Image.open(io.BytesIO(raw)) as im:
                    need(im.getexif().get(274,1)==1,"orientation requires review")
                    w,h0=im.size;row["dimensions"]=[w,h0]
                    a=np.asarray(im.convert("RGB"))[:,:,::-1].copy()
                torch.cuda.synchronize();rr=model.predict(source=a,**cfg);torch.cuda.synchronize()
                need(len(rr)==1 and tuple(rr[0].orig_shape)==(h0,w),"prediction geometry")
                r=rr[0]
                if r.boxes is None or len(r.boxes)==0:
                    need(r.masks is None or not len(r.masks),"orphan masks")
                    masks=np.empty((0,h0,w),np.uint8);scores=[]
                else:
                    need(r.masks is not None and (r.boxes.cls.detach().cpu().numpy()==0).all(),"invalid masks")
                    masks=r.masks.data.detach().cpu().numpy();scores=r.boxes.conf.detach().cpu().numpy()
                row.update(q.metrics(masks,scores,h0,w));row["state"]="SUCCEEDED"
            except Exception as e:row.update(failure_type=type(e).__name__,failure_message=str(e)[:300])
            row["elapsed_seconds"]=time.monotonic()-start
            f=dest/(c["id"]+".json");write(f,row)
            terminals.append({"id":c["id"],"state":row["state"],"sha256":sha(f)})
    out={"scope":p["scope"],"plan_sha256":h,"script_sha256":sha(Path(__file__)),"checkpoint_sha256":q.WEIGHT_SHA,
         "registered":100,"succeeded":sum(t["state"]=="SUCCEEDED" for t in terminals),"terminals":terminals,
         "job_id":os.environ["SLURM_JOB_ID"],"evaluation_access":False,"label_members_opened":0,"provider_calls":0}
    write(dest/"receipt.json",out);print("INFERENCE_SHA256="+sha(dest/"receipt.json"));print("CALIBRATION_INFERENCE_COMPLETE=true")
def feature(v):
    n=v["count"];area=v["area_px"]
    return np.array([v["score_mean"] if n else 0.,v["score_min"] if n else 0.,
                     v["area_fraction"],np.log1p(n),v["excess_instance_area_px"]/max(1,area),float(n==0)])
def fit(x,y,weights):
    weights=np.asarray(weights,float);weights*=len(weights)/weights.sum()
    m=np.average(x,axis=0,weights=weights);s=np.sqrt(np.average((x-m)**2,axis=0,weights=weights));s=np.where(s>1e-12,s,1.)
    z=np.c_[np.ones(len(x)),(x-m)/s];pen=np.diag([0.]+[1.]*x.shape[1])
    coef=np.linalg.solve(z.T@(weights[:,None]*z)+pen,z.T@(weights[:,None]*y))
    return {"mean":m.tolist(),"scale":s.tolist(),"coef":coef.tolist(),"ridge_alpha":1.}
def pred(m,x):
    return np.c_[np.ones(len(x)),(x-np.array(m["mean"]))/np.array(m["scale"])]@np.array(m["coef"])
def foldmap(groups):
    gs=sorted(set(groups),key=stable)
    need(len(gs)>=5,"not enough groups")
    return {g:i%5 for i,g in enumerate(gs)}
def weights(groups):
    from collections import Counter
    c=Counter(groups);return np.array([1/c[g] for g in groups],float)
def curve(scores,bad,ids,total):
    # Descriptive ranking only; stable ID tie-break, no deployable test threshold.
    order=sorted(range(len(ids)),key=lambda i:(float(scores[i]),stable(ids[i])))
    result=[]
    for frac in (.25,.5,.75,1.):
        k=int(np.ceil(frac*len(ids)));sel=order[:k];n_bad=int(bad[sel].sum())
        result.append({"fraction_of_scoreable":frac,"reports":k,"coverage_all_registered":k/total,
          "bad_report_fraction":n_bad/k if k else None,"correct_report_fraction_all_registered":(k-n_bad)/total})
    return result
def policies(rows,total):
    # No evaluation outcomes. Grouped OOF risk ranking on calibration only.
    x=np.array([r["features"] for r in rows]);err=np.array([r["errors"] for r in rows]);y=(err>TOL).astype(float)
    groups=[r["group"] for r in rows];ids=[r["id"] for r in rows]
    fm=foldmap(groups);fold=np.array([fm[g] for g in groups]);oof=np.zeros_like(y)
    for f in range(5):
        tr=fold!=f;te=~tr
        need(tr.any() and te.any(),"empty fold")
        model=fit(x[tr],y[tr],weights([g for g,t in zip(groups,tr) if t]))
        oof[te]=pred(model,x[te])
    curves={}
    for j,k in enumerate(("area","count")):
        b=y[:,j];sc={"mean_confidence":-x[:,0],"min_confidence":-x[:,1],
               "shared_ridge":oof.mean(1),"task_ridge":oof[:,j],"oracle_descriptive":b}
        curves[k]={name:curve(v,b,ids,total) for name,v in sc.items()}
        curves[k]["random_expected"]=[{"reports":int(np.ceil(f*len(ids))),
          "bad_report_fraction":float(b.mean()),
          "correct_report_fraction_all_registered":int(np.ceil(f*len(ids)))*(1-float(b.mean()))/total} for f in (.25,.5,.75,1.)]
    model=fit(x,y,weights(groups))
    # Candidate calibration-only model; not an approved frozen policy.
    # No threshold chosen on test; candidate cutoff from OOF scores.
    cuts={}
    for name,sc in (("shared",oof.mean(1)),("area",oof[:,0]),("count",oof[:,1])):
        cuts[name]={str(f):float(np.quantile(sc,f,method="higher")) for f in (.5,.75)}
    return {"scope":"CALIBRATION_OOF_DESCRIPTIVE_NOT_CONFIRMATORY","feature_order":FEATURES,
       "tolerances_exploratory":TOL.tolist(),"fold_by_session":fm,"curves":curves,
       "candidate_model":model,"candidate_oof_score_cutoffs":cuts,
       "cutoff_note":"Final refit score scale may shift. No guarantee of realised coverage or risk. Not approved for evaluation.",
       "oof_rows":[{"id":i,"group":g,"risk_scores":v.tolist()} for i,g,v in zip(ids,groups,oof)]}
def score(h,rh):
    from PIL import Image
    from scripts.research import phenoguard_releaf_reference_agreement_v01 as ref
    need(sha(Path(ref.__file__))==SCORER_SHA,"reference scorer drift")
    p,cal=checked_plan(h);by={c["stem"]:c for c in cal}
    rr=read(OUT/"inference/receipt.json",rh)
    need(rr["plan_sha256"]==h and rr["script_sha256"]==sha(Path(__file__)) and rr["checkpoint_sha256"]==q.WEIGHT_SHA and rr["registered"]==100 and not rr["evaluation_access"],"inference receipt drift")
    terms={t["id"]:t for t in rr["terminals"]}
    need(len(terms)==len(rr["terminals"])==100 and set(terms)=={c["id"] for c in p["rows"]},"terminal inventory")
    rows=[]
    with ZipFile(ARCH) as z,tempfile.TemporaryDirectory() as td:
        ims,labs=members(z)
        for c in p["rows"]:
            t=terms[c["id"]];v=read(OUT/"inference"/(c["id"]+".json"),t["sha256"])
            need(v["id"]==c["id"] and v["state"]==t["state"],"terminal drift")
            r={"id":c["id"],"group":c["group"],"species":by[c["stem"]]["species"],"state":v["state"],"reference_state":"FAILED"}
            try:
                raw=z.read(ims[c["stem"]])
                with Image.open(io.BytesIO(raw)) as im:
                    need(im.getexif().get(274,1)==1,"orientation");w,h0=im.size
                f=Path(td)/"label.txt";f.write_bytes(z.read(labs[c["stem"]]))
                g=ref.published(f,h0,w,r["species"])
                need(g["area"]>0,"zero reference area")
                r.update(reference_state="SUCCEEDED",reference_area=g["area"],reference_count=g["count"])
                if v["state"]=="SUCCEEDED":
                    need(v["dimensions"]==[w,h0] and v["image_sha256"]==hashlib.sha256(raw).hexdigest(),"image binding")
                    r["errors"]=[abs(v["area_px"]-g["area"])/g["area"],abs(v["count"]-g["count"])]
                    r["features"]=feature(v).tolist()
            except (ValueError,RuntimeError,TypeError,OSError) as e:r["reference_or_join_error"]=str(e)[:300]
            rows.append(r)
    valid=[r for r in rows if "errors" in r and "features" in r]
    need(sum(r["state"]=="SUCCEEDED" for r in rows)==rr["succeeded"],"success count drift")
    err=np.array([r["errors"] for r in valid],float).reshape(-1,2)
    sens=[]
    for a in (.05,.1,.2):
        for c in (1,2,3):
            ok=err<=np.array([a,c])
            sens.append({"area_tolerance":a,"count_tolerance":c,
             "within_tolerance_all_attempts":ok.sum(0).tolist(),"discordant_scoreable":int(np.sum(ok[:,0]!=ok[:,1])),
             "scoreable":len(valid),"registered":100})
    result={"scope":"CALIBRATION_ONLY_PUBLISHED_REFERENCE_AGREEMENT","plan_sha256":h,"inference_sha256":rh,
      "script_sha256":sha(Path(__file__)),"registered":100,"scoreable":len(valid),"model_succeeded":rr["succeeded"],
      "reference_succeeded":sum(r["reference_state"]=="SUCCEEDED" for r in rows),
      "mean_errors_scoreable":err.mean(0).tolist() if len(err) else None,"tolerance_sensitivity":sens,
      "rows":rows,"evaluation_access":False,"human_review_used":False,"provider_calls":0}
    write(OUT/"measurement_score.json",result)
    if len({r["group"] for r in valid})>=5:
        pol=policies(valid,100);pol["measurement_score_sha256"]=sha(OUT/"measurement_score.json")
        write(OUT/"risk_baselines.json",pol)
        print(json.dumps({k:v for k,v in pol.items() if k not in ("oof_rows","fold_by_session","candidate_model")},indent=2))
    else:print("INSUFFICIENT_SCOREABLE_GROUPS_FOR_RISK_BASELINES")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2))
    print("MEASUREMENT_SCORE_SHA256="+sha(OUT/"measurement_score.json"));print("CALIBRATION_BENCHMARK_COMPLETE=true")
def selftest():
    x=np.arange(60,dtype=float).reshape(10,6);y=np.c_[np.arange(10)%2,np.arange(10)%3==0].astype(float)
    m=fit(x,y,np.ones(10));need(pred(m,x).shape==(10,2),"ridge shape")
    groups=[str(i//2) for i in range(10)];need(len(set(foldmap(groups).values()))==5,"group folds")
    c=curve(np.array([0.,1.]),np.array([0.,1.]),["a","b"],3)
    need(c[1]["reports"]==1 and c[1]["correct_report_fraction_all_registered"]==1/3,"all-attempt denominator")
    print("CALIBRATION_SELFTEST_PASS=true")
if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","prepare","infer","score"));p.add_argument("--plan-sha");p.add_argument("--receipt-sha")
    a=p.parse_args();selftest()
    if a.mode=="prepare":make_plan()
    elif a.mode=="infer":infer(a.plan_sha)
    elif a.mode=="score":score(a.plan_sha,a.receipt_sha)
