"""Round 2 class 1: frozen photometric transport feasibility, development only.
AI-assisted research code. Pixel moments are proxies, not acquisition metadata.
No evaluation payload, raw label reads, external calls or new model downloads.
Run infer on Slurm GPU, then score on CPU. No fitting/selection on scored pairs.
"""
from pathlib import Path
from collections import defaultdict
import hashlib,json,io,os,sys,time,subprocess,itertools
from zipfile import ZipFile
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_releaf_calibration_benchmark_v01 as cal
q=cal.q
BASE=cal.ST
OUT=BASE/"releaf_instrument_audit_dev_v0.3"
ROUND=ROOT/"data/_staging/phenoguard_round2_preflight_v0.1/receipt.json"
PINS={ROUND:"a6eb152678ec40f676518c71a3be48c0281d767c5678d2ced4bd576e139cc749",
 cal.OUT/"plan.json":"112d8444adedad044aac4c91b964d42c953fa2d82763710744cebb243db1f60d",
 cal.OUT/"inference/receipt.json":"3cf8562de4205421b99e8c81749497633908a923eb402001417cadf843ea5411",
 cal.OUT/"measurement_score.json":"fb81dc0ba441521a9e683b98c6582573fd1aeb185f2d09d08019b04f6c8db953"}
CFG={"scope":"EXPOSED_RELEAF_CALIBRATION_DEVELOPMENT_ONLY",
 "primary":"one_way_luma_transport","orientation":"lexicographically later session transported to earlier session",
 "transport":"RGB shared affine luminance mean and SD; per-crop source moments, target session median moments; gain clipped [.5,2], offset clipped [-.2,.2]",
 "comparators":["naive","common_target","target_bank_tta","flips_tta","transfer_nuisance_ridge","transfer_output_ridge"],
 "secondary":["symmetric_transport","rgb_channel_transport","same_species_only","all_pairs"],
 "min_reference_difference":1.,"min_pair_crops":2,"gate":{"r2_min":.25,"slope_min":.5,"slope_max":1.5,"mse_ratio_naive_max":.7,"mse_ratio_best_baseline_max":.9},
 "notes":["No scale/cropping/sharpness interventions: fixed photometric pilot.",
 "Neither marginal image moments nor matching moments proves acquisition causation.",
 "Contrast prediction R2 is 1-SSE/SST, not squared Pearson correlation.",
 "Strongest conventional comparator selected descriptively on development; residual regression uses labels from neither member session.",
 "No independent generalisation, causal biology, or actual agent efficacy claim."]}
need,sha,read,write=cal.need,cal.sha,cal.read,cal.write
def moments(a):
    x=a.astype(np.float64)/255.
    # BGR input (same convention as original inference).
    l=x@np.array([.114,.587,.299])
    return np.r_[l.mean(),l.std(),x.mean((0,1)),x.std((0,1))]
def transport(a,s,t,mode):
    x=a.astype(np.float64)/255.
    if mode=="luma":
        gain=float(np.clip(t[1]/max(s[1],.02),.5,2.));offset=float(np.clip(t[0]-gain*s[0],-.2,.2))
    else:
        gain=np.clip(t[5:8]/np.maximum(s[5:8],.02),.5,2.);offset=np.clip(t[2:5]-gain*s[2:5],-.2,.2)
    z=x*gain+offset
    b=np.rint(255*np.clip(z,0,1)).astype(np.uint8)
    return b,{"gain":np.asarray(gain).tolist(),"offset":np.asarray(offset).tolist(),"clipped_fraction":float(((z<0)|(z>1)).mean()),
              "moment_distance_before":float(np.linalg.norm(s[:2]-t[:2])),"moment_distance_after":float(np.linalg.norm(moments(b)[:2]-t[:2]))}
def selftest():
    a=np.tile(np.arange(64,192,dtype=np.uint8)[None,:,None],(16,1,3));s=moments(a)
    b,v=transport(a,s,s,"luma");need(np.array_equal(a,b),"identity transform")
    t=s.copy();t[0]+=.04
    b,v=transport(a,s,t,"luma");need(b.shape==a.shape and v["moment_distance_after"]<.003,"mean transport")
    need(np.allclose(np.array([3.,4.])-np.array([1.,2.]),[2,2]),"contrast sign")
    print("INSTRUMENT_SELFTEST_PASS=true")
def inputs():
    for p,h in PINS.items():need(sha(p)==h,"source hash drift "+str(p))
    r=read(ROUND,PINS[ROUND]);need(r["releaf"]["quantities"]["count"]["class1"]["gate_pass"] is True,"preflight gate")
    p,_=cal.checked_plan(PINS[cal.OUT/"plan.json"])
    r=read(cal.OUT/"inference/receipt.json",PINS[cal.OUT/"inference/receipt.json"])
    need(r["registered"]==r["succeeded"]==100 and not r["evaluation_access"],"inference scope")
    terms={z["id"]:z for z in r["terminals"]};need(len(terms)==100,"terminal inventory")
    old={i:read(cal.OUT/"inference"/(i+".json"),t["sha256"]) for i,t in terms.items()}
    need(set(old)=={z["id"] for z in p["rows"]} and all(v["state"]=="SUCCEEDED" for v in old.values()),"old inference rows")
    return p,old
def infer():
    import torch,ultralytics
    from ultralytics import YOLO,settings
    from PIL import Image
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available() and os.environ.get("YOLO_OFFLINE")=="true" and os.environ.get("HF_HUB_OFFLINE")=="1" and not any(os.environ.get(k) for k in ("OPENROUTER_API_KEY","OPENAI_API_KEY","HF_TOKEN","WANDB_API_KEY")),"runtime guard")
    need(not OUT.exists(),"preserve prior output")
    p,old=inputs();s=read(q.OUT/"receipt.json",cal.SMOKE_SHA)
    pkg=subprocess.check_output([sys.executable,"-m","pip","freeze"])
    need(sha(q.WEIGHTS)==q.WEIGHT_SHA and torch.__version__==s["torch"] and ultralytics.__version__==s["ultralytics"] and hashlib.sha256(pkg).hexdigest()==s["package_freeze_sha256"],"checkpoint/runtime drift")
    cfg=s["config"];need(cfg=={"imgsz":768,"conf":.3,"iou":.7,"retina_masks":True,"device":0,"verbose":False,"save":False,"half":False},"model config")
    groups=defaultdict(list)
    for z in p["rows"]:groups[z["group"]].append(z["id"])
    eligible=sorted(g for g,ids in groups.items() if len(ids)>=2);need(len(groups)==60 and len(eligible)==23,"group inventory")
    by={z["id"]:z for z in p["rows"]}
    stat={}
    with ZipFile(cal.ARCH) as archive:
        ims,_=cal.members(archive)
        def image(i):
            z=by[i];raw=archive.read(ims[z["stem"]])
            need(hashlib.sha256(raw).hexdigest()==old[i]["image_sha256"],"image hash")
            with Image.open(io.BytesIO(raw)) as im:
                need(im.getexif().get(274,1)==1 and list(im.size)==old[i]["dimensions"],"geometry")
                return np.asarray(im.convert("RGB"))[:,:,::-1].copy()
        for i in sorted(by):stat[i]=moments(image(i))
        target={g:np.median([stat[i] for i in groups[g]],axis=0) for g in eligible}
        common=np.median(list(target.values()),axis=0)
        jobs=[]
        # One identity per crop; all eligible crops get identical banks.
        for i in sorted(by):
            jobs.append((i,"identity",""))
            if by[i]["group"] in eligible:
                jobs.extend((i,m,t) for m,t in [("common",""),("hflip",""),("vflip","")])
                for t in eligible:
                    if t!=by[i]["group"]:
                        jobs.append((i,"luma",t))
                        jobs.append((i,"rgb",t))
        plan={"config":CFG,"script_sha256":sha(Path(__file__)),"checkpoint_sha256":q.WEIGHT_SHA,
         "calibration_plan_sha256":PINS[cal.OUT/"plan.json"],"groups":dict(groups),"eligible_groups":eligible,
         "moment_by_id":{i:v.tolist() for i,v in stat.items()},"target_moments":{g:v.tolist() for g,v in target.items()},
         "common_target":common.tolist(),"jobs":jobs,"registered_forwards":len(jobs),"reference_values_loaded":False}
        OUT.mkdir(mode=0o700);write(OUT/"plan.json",plan)
        print("AUDIT_REGISTERED_FORWARDS="+str(len(jobs)),flush=True)
        settings.update({"sync":False});model=YOLO(str(q.WEIGHTS),task="segment")
        need(model.task=="segment","unexpected model task")
        def predict(a):
            torch.cuda.synchronize();r=model.predict(source=a,**cfg);torch.cuda.synchronize()
            need(len(r)==1 and tuple(r[0].orig_shape)==a.shape[:2],"prediction geometry");r=r[0]
            if r.boxes is None or not len(r.boxes):
                need(r.masks is None or not len(r.masks),"orphan masks");return 0
            need(r.masks is not None and len(r.masks.data)==len(r.boxes) and bool((r.boxes.cls.detach().cpu().numpy()==0).all()),"invalid prediction")
            return int(len(r.boxes))
        # Full identity replay before any intervention forwards.
        results=[];last=None;a=None
        with (OUT/"attempts.jsonl").open("x") as f:
            order=[j for j in jobs if j[1]=="identity"]+[j for j in jobs if j[1]!="identity"]
            for k,(i,m,t) in enumerate(order):
                start=time.monotonic()
                if i!=last:a=image(i);last=i
                diag=None
                if m=="identity":b=a
                elif m=="hflip":b=a[:,::-1].copy()
                elif m=="vflip":b=a[::-1].copy()
                elif m=="common":b,diag=transport(a,stat[i],common,"luma")
                else:b,diag=transport(a,stat[i],target[t],m)
                row={"id":i,"mode":m,"target":t,"state":"FAILED","diagnostics":diag}
                try:
                    n=predict(b);row.update(state="SUCCEEDED",count=n)
                except Exception as e:row.update(error_type=type(e).__name__,error=str(e)[:200])
                row["elapsed_seconds"]=time.monotonic()-start;results.append(row);f.write(json.dumps(row,allow_nan=False)+"\n");f.flush()
                if m=="identity":need(row["state"]=="SUCCEEDED" and row["count"]==old[i]["count"],"identity count replay mismatch "+i)
                if (k+1)%100==0:print("AUDIT_ATTEMPTS="+str(k+1)+"/"+str(len(jobs)),flush=True)
        receipt={"scope":CFG["scope"],"script_sha256":sha(Path(__file__)),"plan_sha256":sha(OUT/"plan.json"),
          "attempts_sha256":sha(OUT/"attempts.jsonl"),"registered":len(jobs),"succeeded":sum(r["state"]=="SUCCEEDED" for r in results),
          "identity_exact":100,"evaluation_payload_reads":0,"raw_label_reads":0,"provider_calls":0,"job_id":os.environ["SLURM_JOB_ID"]}
        write(OUT/"inference_receipt.json",receipt);print("AUDIT_INFERENCE_SHA256="+sha(OUT/"inference_receipt.json"));print("AUDIT_INFERENCE_COMPLETE=true")
def summary(y,p):
    y,p=np.asarray(y),np.asarray(p);e=p-y
    return {"pairs":len(y),"mse":float(np.mean(e**2)),"rmse":float(np.sqrt(np.mean(e**2))),"strict_sign_flips":int((y*p<0).sum()),"predicted_ties":int((p==0).sum())}
def score():
    p,old=inputs()
    ir=json.loads((OUT/"inference_receipt.json").read_text())
    need(ir["script_sha256"]==sha(Path(__file__)) and ir["plan_sha256"]==sha(OUT/"plan.json") and ir["attempts_sha256"]==sha(OUT/"attempts.jsonl") and ir["identity_exact"]==100,"inference binding")
    pl=json.loads((OUT/"plan.json").read_text());need(pl["config"]==CFG,"plan config")
    raw=[json.loads(l) for l in (OUT/"attempts.jsonl").read_text().splitlines()]
    rec={(r["id"],r["mode"],r["target"]):r for r in raw}
    need(len(rec)==len(raw)==ir["registered"] and set(rec)=={tuple(j) for j in pl["jobs"]},"attempt inventory")
    # No complete-case rescue: failed forward closes gate.
    if ir["succeeded"]!=ir["registered"] or any(r["state"]!="SUCCEEDED" for r in raw):
        write(OUT/"score.json",{"scope":CFG["scope"],"gate_pass":False,"decision":"INCOMPLETE_ATTEMPTS","inference_sha256":sha(OUT/"inference_receipt.json")})
        print("AUDIT_INCOMPLETE_ATTEMPTS=true");return
    gold=read(cal.OUT/"measurement_score.json",PINS[cal.OUT/"measurement_score.json"])
    need(gold["scoreable"]==100 and not gold["evaluation_access"],"gold scope")
    by={r["id"]:r for r in gold["rows"]};ids=sorted(by);groups=pl["groups"];eligible=pl["eligible_groups"]
    need(set(ids)==set(old),"reference inventory")
    y=np.array([by[i]["reference_count"] for i in ids],float);a=np.array([old[i]["count"] for i in ids],float)
    g=np.array([by[i]["group"] for i in ids]);err=a-y
    x=np.array([pl["moment_by_id"][i] for i in ids]);features=np.array([by[i]["features"] for i in ids])
    xx=np.c_[x,features,a]
    def val(i,m,t=""):return rec[i,m,t]["count"]
    def mean(h,m,t=""):return float(np.mean([val(i,m,t) for i in groups[h]]))
    def correction(xmat,lo,hi):
        tr=(g!=lo)&(g!=hi)
        model=cal.fit(xmat[tr],err[tr,None],cal.weights(g[tr].tolist()))
        z=cal.pred(model,xmat[~tr]).reshape(-1)
        gg=g[~tr]
        return float(z[gg==hi].mean()-z[gg==lo].mean())
    pairs=[]
    for lo,hi in itertools.combinations(eligible,2):
        truth=float(y[g==hi].mean()-y[g==lo].mean());naive=float(a[g==hi].mean()-a[g==lo].mean())
        direct=mean(hi,"luma",lo)-mean(lo,"identity")
        reverse=mean(hi,"identity")-mean(lo,"luma",hi)
        rgb=mean(hi,"rgb",lo)-mean(lo,"identity")
        common=mean(hi,"common")-mean(lo,"common")
        def bank(h):return np.mean([mean(h,"identity")]+[mean(h,"luma",t) for t in eligible if t!=h])
        flip=np.mean([mean(hi,m)-mean(lo,m) for m in ("identity","hflip","vflip")])
        preds={"naive":naive,"one_way_luma_transport":direct,"symmetric_transport":.5*(direct+reverse),"rgb_channel_transport":rgb,
          "common_target":common,"target_bank_tta":float(bank(hi)-bank(lo)),"flips_tta":float(flip),
          "transfer_nuisance_ridge":naive-correction(x,lo,hi),"transfer_output_ridge":naive-correction(xx,lo,hi)}
        species=[{str(by[i]["species"]) for i in groups[h]} for h in (lo,hi)]
        pairs.append({"lo":lo,"hi":hi,"reference":truth,"informative":abs(truth)>=1-1e-12,
          "same_species":len(species[0])==len(species[1])==1 and species[0]==species[1],"predictions":preds})
    primary=[r for r in pairs if r["informative"]];need(len(pairs)==253 and len(primary)==210,"pair inventory drift")
    def table(rows):
        if not rows:return None
        return {m:summary([r["reference"] for r in rows],[r["predictions"][m] for r in rows]) for m in rows[0]["predictions"]}
    stats=table(primary);need(stats["naive"]["strict_sign_flips"]==40 and abs(stats["naive"]["rmse"]-5.543741406583535)<1e-9,"preflight replay")
    d=np.array([r["predictions"]["naive"]-r["reference"] for r in primary]);h=np.array([r["predictions"]["naive"]-r["predictions"][CFG["primary"]] for r in primary])
    sst=float(((d-d.mean())**2).sum());r2=1-float(((h-d)**2).sum())/sst if sst>0 else None
    slope=float(np.cov(d,h,ddof=0)[0,1]/np.var(d)) if np.var(d)>0 else None
    best=min(CFG["comparators"],key=lambda m:stats[m]["mse"])
    mse=stats[CFG["primary"]]["mse"];bn=stats["naive"]["mse"];bb=stats[best]["mse"]
    criteria={"r2":r2 is not None and r2>=.25,"slope":slope is not None and .5<=slope<=1.5,"naive":mse<=.7*bn,"best_baseline":bb>0 and mse<=.9*bb}
    diag=[r["diagnostics"] for r in raw if r["mode"]=="luma"]
    result={"scope":CFG["scope"],"config":CFG,"inference_sha256":sha(OUT/"inference_receipt.json"),"primary_pairs":len(primary),
      "primary_stats":stats,"all_pairs_stats":table(pairs),"same_species_informative_stats":table([r for r in primary if r["same_species"]]),
      "r2_predictive":r2,"slope_estimated_on_true_differential_error":slope,"best_baseline":best,
      "mse_ratio_naive":mse/bn,"mse_ratio_best":mse/bb if bb else None,"criteria":criteria,"gate_pass":all(criteria.values()),
      "luma_mean_clipped_fraction":float(np.mean([r["clipped_fraction"] for r in diag])),
      "luma_mean_moment_distance_before":float(np.mean([r["moment_distance_before"] for r in diag])),
      "luma_mean_moment_distance_after":float(np.mean([r["moment_distance_after"] for r in diag])),
      "pairs":pairs,"independent_test":False,"causal_identification_established":False,"actual_agent_evaluated":False}
    write(OUT/"score.json",result);print(json.dumps({k:v for k,v in result.items() if k!="pairs"},indent=2))
    print("AUDIT_SCORE_SHA256="+sha(OUT/"score.json"));print("AUDIT_SCORE_COMPLETE=true")
if __name__=="__main__":
    os.umask(0o077);selftest()
    need(len(sys.argv)==2 and sys.argv[1] in ("selftest","infer","score"),"mode")
    if sys.argv[1]=="infer":infer()
    if sys.argv[1]=="score":score()
