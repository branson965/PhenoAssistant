"""C1: selective reporting development screen. AI-assisted research code.
Frozen configuration in this file; no independent efficacy or theorem claim.
Only previously exposed ReLeaf calibration and CanolaTrack official train.
No new data downloads, validation payloads, RGB reads, GPU, provider calls.
"""
from pathlib import Path
from collections import defaultdict,Counter
import csv,hashlib,json,math,os,re,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_canolatrack_train_feasibility_v01 as ct
BASE=ROOT/"data/_staging/external_source_metadata_v0.1"
OUT=ROOT/"data/_staging/c1_dev_v0.1"
R=BASE/"releaf_calibration_benchmark_v0.1"
T=BASE/"canolatrack_train_feasibility_v0.1"
J=BASE/"canolatrack_joint_contrast_dev_v0.2"
PINS={
 R/"plan.json":"112d8444adedad044aac4c91b964d42c953fa2d82763710744cebb243db1f60d",
 R/"inference/receipt.json":"3cf8562de4205421b99e8c81749497633908a923eb402001417cadf843ea5411",
 R/"measurement_score.json":"fb81dc0ba441521a9e683b98c6582573fd1aeb185f2d09d08019b04f6c8db953",
 T/"receipt.json":"326cceb23372a4d8e260979f378ae9555b82d704cee55432a0c1bbcc6d5b3461",
 J/"receipt.json":"fd3b695c45458195e5e806201824997ac6491f8590fdb27a8228c3c48b7fd9dd",
 Path(ct.__file__):"8cd91ae0bb2c57bcc136c36c6979fc57db6c125ed036d9dd2c75402c7ea5fc56"}
REV="fbd27d90d23e0a7fa562f7af5b6f54af1976dd08"
CONFIG={"scope":"EXPOSED_DEVELOPMENT_ONLY","frozen":True,"seed":20261203,"repeats":200,
 "fit_fraction":.3,"cal_fraction":.4,"alpha":.1,"top_k":{"releaf":5,"canola":3},
 "random_fraction":.2,"fit_threshold_quantile":.75,"test_threshold_quantile":.8,
 "control_max":.13,"H1_min":.15,"H2_max":.12,"min_finite":.5,"max_median_radius_ratio":1.5,
 "session_rule":"one crop per session, minimum salted SHA256 of registered opaque ID, before checking eligibility",
 "canola_grid":"first, upper middle (index 13), last of pinned 26-rank grid",
 "releaf_claims":["count","projected_union_image_fraction"],
 "canola_claims":["count_first","count_middle","count_last","footprint_first","footprint_middle","footprint_last","count_change","footprint_change"],
 "notes":["No model-selected specimens or true agent episodes in this screen.",
 "Random control upper gate only: conservative intervals and ties are allowed.",
 "H1 is descriptive repeated-split screening, not independent replicates or a hypothesis test.",
 "No FCR theorem claimed for BY-style comparator or variable-size reports.",
 "Finite-only errors reported separately; vacuous sets count as covered but not informative.",
 "ReLeaf crop representative and Canola complete cases are eligibility-restricted; no exchangeability claim."]}
RULES=("random20","top_k","test80","fit75","discordance20")
METHODS=("single_marginal","unconditional_joint","locally_scaled_joint","mondrian_joint","by_style_joint","bonferroni_joint","swap_joint","known_rule_jomi")
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read(p,h):
    need(sha(p)==h,"hash drift: "+str(p));return json.loads(p.read_text())
def dump(p,x):
    with p.open("x") as f:json.dump(x,f,indent=2,allow_nan=False);f.write("\n")
def stable(x):
    return hashlib.sha256(("C1-session-20261203:"+str(x)).encode()).hexdigest()
def releaf():
    p,r,s=(read(f,PINS[f]) for f in (R/"plan.json",R/"inference/receipt.json",R/"measurement_score.json"))
    need(p["registered"]==r["registered"]==s["registered"]==100 and not any(x["evaluation_access"] for x in (p,r,s)),"ReLeaf scope")
    need(r["plan_sha256"]==s["plan_sha256"]==PINS[R/"plan.json"] and s["inference_sha256"]==PINS[R/"inference/receipt.json"],"ReLeaf binding")
    by={x["id"]:x for x in p["rows"]};terms={x["id"]:x for x in r["terminals"]};gold={x["id"]:x for x in s["rows"]}
    need(len(by)==len(terms)==len(gold)==100 and set(by)==set(terms)==set(gold),"ReLeaf inventory")
    groups=defaultdict(list)
    for i,x in by.items():groups[x["group"]].append(i)
    need(len(groups)==60,"ReLeaf session inventory")
    rep={min(ids,key=stable) for ids in groups.values()}
    rows=[]
    for i in sorted(by):
        x=gold[i];v=read(R/"inference"/(i+".json"),terms[i]["sha256"])
        need(x["group"]==by[i]["group"] and v["id"]==i and v["state"]==terms[i]["state"],"ReLeaf row drift")
        ok=x["state"]==x["reference_state"]==v["state"]=="SUCCEEDED" and "errors" in x
        row={"id":i,"group":x["group"],"representative":i in rep,"eligible":ok}
        if ok:
            w,h=v["dimensions"];need(w>0 and h>0,"invalid dimensions")
            y=[x["reference_count"],x["reference_area"]/(w*h)]
            a=[v["count"],v["area_px"]/(w*h)]
            need(abs(a[1]-v["area_fraction"])<1e-8,"area fraction drift")
            need(np.allclose([abs(v["area_px"]-x["reference_area"])/x["reference_area"],abs(a[0]-y[0])],x["errors"]),"reference replay mismatch")
            row.update(reference=y,prediction=a)
        rows.append(row)
    return rows
def canola():
    from huggingface_hub import hf_hub_download
    t=read(T/"receipt.json",PINS[T/"receipt.json"]);j=read(J/"receipt.json",PINS[J/"receipt.json"])
    need(t["revision"]==j["revision"]==REV and t["validation_file_downloads"]==j["validation_reads"]==0 and j["training_receipt_sha256"]==PINS[T/"receipt.json"] and j["grid_points"]==26,"Canola scope")
    by={x["plant"]:x for x in t["rows"]};grid=j["rows"]
    need(len(by)==len(grid)==147 and set(by)==set(grid),"Canola inventory")
    gt={};proposal="proposals/det_db_train.json"
    for p in t["source_hashes"]:
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/gt/gt\.txt",p)
        if m:gt[m[1]]=p
        else:need(p==proposal,"nontraining path")
    need(set(gt)==set(by) and proposal in t["source_hashes"],"Canola source inventory")
    def get(p):
        need(p==proposal or p in gt.values(),"Canola allowlist")
        f=Path(hf_hub_download(ct.REPO,p,repo_type="dataset",revision=REV,local_files_only=True,token=False))
        need(sha(f)==t["source_hashes"][p],"cached file drift");return f
    wanted={}
    for i,g in grid.items():
        f=g["selected_frames"];need(len(f)==26 and f==sorted(set(f)) and [f[0],f[-1]]==by[i]["frames"],"rank grid drift")
        wanted[i]=[f[0],f[13],f[-1]]
    pred=defaultdict(dict)
    for k,lines in json.loads(get(proposal).read_text()).items():
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/(\d+)\.txt",k)
        need(m and m[1] in by and isinstance(lines,list),"proposal schema")
        i,f=m[1],int(m[2])
        if f not in wanted[i]:continue
        need(f not in pred[i],"duplicate proposal")
        bs=[]
        for line in lines:
            z=[float(v) for v in line.split(",")];need(len(z)==5 and math.isfinite(z[4]) and 0<=z[4]<=1,"proposal values")
            bs.append(ct.box(*z[:4]))
        pred[i][f]=ct.measures(bs)
    rows=[]
    for i,p in sorted(gt.items()):
        bs=defaultdict(list);seen=set()
        with get(p).open(newline="") as f:
            for z in csv.reader(f):
                if not z:continue
                need(len(z)>=6,"GT schema")
                a,b=int(z[0]),int(z[1]);need((a,b) not in seen,"duplicate GT");seen.add((a,b))
                if a in wanted[i]:bs[a].append(ct.box(*map(float,z[2:6])))
        frames=wanted[i];ok=all(f in bs and f in pred[i] for f in frames)
        row={"id":i,"group":i,"representative":True,"eligible":ok,"selected_frames":frames}
        if ok:
            y=np.array([ct.measures(bs[f]) for f in frames]);a=np.array([pred[i][f] for f in frames])
            need(by[i]["state"]=="SCOREABLE" and np.allclose(y[[0,2]],by[i]["reference"]) and np.allclose(a[[0,2]],by[i]["prediction"]),"endpoint replay drift")
            row.update(reference=np.r_[y[:,0],y[:,1],y[2]-y[0]].tolist(),prediction=np.r_[a[:,0],a[:,1],a[2]-a[0]].tolist())
        rows.append(row)
    return rows
def q(scores,alpha=.1):
    a=np.sort(np.array(scores,float));k=math.ceil((len(a)+1)*(1-alpha)-1e-12)
    return float(a[k-1]) if 1<=k<=len(a) else math.inf
def ranks(x):
    u,ix,n=np.unique(x,return_inverse=True,return_counts=True)
    return (np.cumsum(n)-.5*n)[ix]/len(x)
def top(x,k):
    # Slot ID tie break, held fixed in every replay.
    order=np.lexsort((np.arange(len(x)),-x))
    m=np.zeros(len(x),bool);m[order[:k]]=True;return m
def selection(x,rule,stat,other,k,threshold,random_mask):
    if rule=="random20":return random_mask.copy()
    v=x[:,stat]
    if rule=="top_k":return top(v,k)
    if rule=="test80":return v>=np.quantile(v,.8)
    if rule=="fit75":return v>=threshold
    if rule=="discordance20":return top(abs(ranks(v)-ranks(x[:,other])),max(1,math.ceil(.2*len(v))))
    raise ValueError(rule)
def local_scale(fx,fe,floor,xx):
    z=abs(fx);z0=z-z.mean(0);den=(z0*z0).sum(0)
    b=np.maximum(0,np.divide((z0*(fe-fe.mean(0))).sum(0),den,out=np.zeros(fx.shape[1]),where=den>1e-20))
    a=np.maximum(floor,fe.mean(0)-b*z.mean(0))
    return np.maximum(floor,a+b*abs(xx))
def native(v):
    return float(v) if math.isfinite(float(v)) else None
def summarize(rs):
    n=len(rs);finite=[r for r in rs if r["finite"]];rat=[r["ratio"] for r in finite if r["ratio"] is not None]
    radii=np.array([r["radius"] for r in finite],float)
    return {"reports":n,"miscoverage":sum(r["miss"] for r in rs)/n if n else None,
        "finite_fraction":len(finite)/n if n else None,"finite_only_miscoverage":sum(r["miss"] for r in finite)/len(finite) if finite else None,
        "median_finite_radius_native":np.median(radii,axis=0).tolist() if finite else None,
        "median_finite_radius_ratio":float(np.median(rat)) if rat else None,
        "median_matched_reference_size":float(np.median([r["matched"] for r in rs])) if n else None,
        "mean_episode_false_coverage_proportion":None}
def screen(source,rows,dir):
    elig=[r for r in rows if r["representative"] and r["eligible"]]
    need(len({r["group"] for r in elig})==len(elig) and len(elig)>=30,"independent proxy inventory insufficient")
    y=np.array([r["reference"] for r in elig],float);x=np.array([r["prediction"] for r in elig],float)
    need(x.shape==y.shape and np.isfinite(x).all() and np.isfinite(y).all(),"nonfinite input")
    n,d=x.shape;stat,other=(0,1) if source=="releaf" else (6,7)
    floor=np.array([1,1e-6] if source=="releaf" else [1]*3+[1e-6]*3+[1,1e-6])
    need(d==len(floor),"claim dimension")
    rng=np.random.default_rng(CONFIG["seed"]);allrec=defaultdict(list);episodes=[]
    with (dir/"records.jsonl").open("x") as stream:
        for rep in range(CONFIG["repeats"]):
            order=rng.permutation(n);nf=int(.3*n);nc=int(.4*n);fi,ca,te=order[:nf],order[nf:nf+nc],order[nf+nc:]
            fx,cx,tx=x[fi],x[ca],x[te];fe,ce,ee=abs(y[fi]-fx),abs(y[ca]-cx),abs(y[te]-tx)
            w=np.maximum(floor,np.quantile(fe,.8,axis=0,method="higher"))
            cs=np.max(ce/w,axis=1);ts=np.max(ee/w,axis=1);qu=q(cs)
            lc=local_scale(fx,fe,floor,cx);lt=local_scale(fx,fe,floor,tx);ql=q(np.max(ce/lc,axis=1))
            cuts=np.unique(np.quantile(fx[:,stat],[.25,.5,.75]))
            cbin=np.searchsorted(cuts,cx[:,stat],side="right");tbin=np.searchsorted(cuts,tx[:,stat],side="right")
            threshold=float(np.quantile(fx[:,stat],.75));k=CONFIG["top_k"][source]
            random_mask=np.zeros(len(te),bool);random_mask[rng.choice(len(te),size=max(1,math.ceil(.2*len(te))),replace=False)]=True
            ep={"repeat":rep,"fit":[elig[i]["id"] for i in fi],"calibration":[elig[i]["id"] for i in ca],"test":[elig[i]["id"] for i in te],"rules":{}}
            for rule in RULES:
                sel=selection(tx,rule,stat,other,k,threshold,random_mask);selected=np.flatnonzero(sel)
                ep["rules"][rule]={"selected_slots":selected.tolist(),"n_reports":len(selected)}
                for jj in selected:
                    match=[]
                    for ii in range(nc):
                        z=tx.copy();z[jj]=cx[ii]
                        if selection(z,rule,stat,other,k,threshold,random_mask)[jj]:match.append(ii)
                    # Known fixed-rule exact JOMI; same reference set as full
                    # replay by construction. Top-k verifies closed form.
                    if rule=="top_k":
                        closed=[]
                        for ii in range(nc):
                            outrank=sum((tx[h,stat]>cx[ii,stat]) or (tx[h,stat]==cx[ii,stat] and h<jj) for h in range(len(tx)) if h!=jj)
                            if outrank<k:closed.append(ii)
                        need(match==closed,"top-k closed form mismatch")
                    if rule=="fit75":need(match==np.flatnonzero(cx[:,stat]>=threshold).tolist(),"threshold closed form mismatch")
                    if rule=="random20":need(len(match)==nc,"random replay mismatch")
                    qs=q(cs[match]);qm=q(cs[cbin==tbin[jj]])
                    single=q(ce[:,stat]);base=qu*w
                    vals={
                      "single_marginal":(np.array([single]),np.array([ee[jj,stat]]),np.array([base[stat]]),nc),
                      "unconditional_joint":(base,ee[jj],base,nc),
                      "locally_scaled_joint":(ql*lt[jj],ee[jj],base,nc),
                      "mondrian_joint":(qm*w,ee[jj],base,int((cbin==tbin[jj]).sum())),
                      "by_style_joint":(q(cs,.1*len(selected)/len(te))*w,ee[jj],base,nc),
                      "bonferroni_joint":(q(cs,.1/len(te))*w,ee[jj],base,nc),
                      "swap_joint":(qs*w,ee[jj],base,len(match)),
                      "known_rule_jomi":(qs*w,ee[jj],base,len(match))}
                    for method,(rad,err,den,matched) in vals.items():
                        finite=bool(np.isfinite(rad).all());ratio=float(np.median(rad/den)) if finite and np.isfinite(den).all() and (den>0).all() else None
                        rec={"repeat":rep,"rule":rule,"method":method,"unit":elig[te[jj]]["id"],"slot":int(jj),
                            "matched":matched,"miss":bool((err>rad+1e-12).any()),"finite":finite,
                            "radius":[native(v) for v in rad],"ratio":ratio}
                        allrec[rule,method].append(rec);stream.write(json.dumps(rec,allow_nan=False)+"\n")
            episodes.append(ep)
    stats={}
    for rule in RULES:
        stats[rule]={}
        for method in METHODS:
            rs=allrec[rule,method];v=summarize(rs);by=defaultdict(list)
            for r in rs:by[r["repeat"]].append(r["miss"])
            v["mean_episode_false_coverage_proportion"]=float(np.mean([np.mean(by[i]) if by[i] else 0 for i in range(CONFIG["repeats"])]))
            stats[rule][method]=v
    control=stats["random20"]["unconditional_joint"]["miscoverage"]
    h1=[k for k in RULES[1:] if stats[k]["unconditional_joint"]["miscoverage"] is not None and stats[k]["unconditional_joint"]["miscoverage"]>=CONFIG["H1_min"]]
    def informative(v):
        return v["miscoverage"] is not None and v["miscoverage"]<=.12 and v["finite_fraction"]>=.5
    # Require the usefulness condition on an affected rule, not on random.
    useful=[k for k in h1 if informative(stats[k]["swap_joint"]) and stats[k]["swap_joint"]["median_finite_radius_ratio"] is not None and stats[k]["swap_joint"]["median_finite_radius_ratio"]<=1.5]
    valid=all(stats[k]["swap_joint"]["miscoverage"] is not None and stats[k]["swap_joint"]["miscoverage"]<=.12 for k in RULES)
    needed=[k for k in useful if not any(informative(stats[k][m]) for m in ("locally_scaled_joint","mondrian_joint"))]
    decision=("INVALID_RUN" if control is None or control>.13 else "STOP_C1_ON_THIS_SOURCE" if not h1 else "FALLBACK" if not valid or not useful else "PROCEED_TO_AGENT_PROBE" if needed else "PHENOMENON_ONLY")
    dump(dir/"episodes.json",episodes)
    result={"source":source,"registered_rows":len(rows),"registered_groups":len({r["group"] for r in rows}),
        "selected_representatives":sum(r["representative"] for r in rows),"eligible_representatives":len(elig),
        "fit_per_repeat":nf,"calibration_per_repeat":nc,"test_per_repeat":n-nf-nc,
        "config":CONFIG,"stats":stats,"H1_rules":h1,"H2_usable_affected_rules":useful,
        "conventional_threat_unresolved_rules":needed,"decision":decision,
        "note":"Known-rule JOMI ties swap exactly; no claim of replay advantage. Single marginal scores only one claim, not the joint event. Repeated splits share units; descriptive screening only."}
    dump(dir/"results.json",result)
    return result
def export(source,rows,dir):
    with (dir/"units.csv").open("x",newline="") as f:
        w=csv.writer(f);w.writerow(["source","group_id","unit_id","quantity","index","reference","prediction"])
        for r in rows:
            if not r["eligible"]:continue
            for k,(a,b) in enumerate(zip(r["reference"],r["prediction"])):
                w.writerow([source,r["group"],r["id"],CONFIG[source+"_claims"][k],k,a,b])
    dump(dir/"inventory.json",[{k:v for k,v in r.items() if k not in ("reference","prediction")} for r in rows])
def selftest():
    need(q(range(8))==math.inf and q(range(9))==8,"finite quantile floor")
    need(q([0]*20)==0,"ties")
    a=np.array([[3.,4.],[2.,3.],[2.,1.]])
    need(top(a[:,0],2).tolist()==[True,True,False],"slot tie break")
    # Exhaustively check selective rank coverage over all eligible
    # assignments from a fixed multiset; not a distributional simulation.
    scores=np.arange(20.);v=np.arange(20.)
    for threshold in (0,5,10,15):
        chosen=np.flatnonzero(v>=threshold);miss=0
        for j in chosen:
            miss+=int(scores[j]>q(scores[chosen[chosen!=j]]))
        need(miss/len(chosen)<=.1+1e-12,"selective rank selftest")
    need(np.all(local_scale(a,abs(a),np.array([1.,1.]),a)>0),"positive local scale")
    print("C1_SELFTEST_PASS=true")
def main():
    os.umask(0o077);selftest()
    if sys.argv[1:]==["--self-test"]:return
    need(not sys.argv[1:],"unexpected arguments")
    need(os.environ.get("HF_HUB_OFFLINE")=="1" and not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY")),"offline credential guard")
    need(not OUT.exists(),"preserve existing run")
    for p,h in PINS.items():need(sha(p)==h,"source hash drift")
    sources={"releaf":releaf(),"canola":canola()}
    OUT.mkdir(mode=0o700);dump(OUT/"frozen_config.json",CONFIG)
    summaries={}
    for source,rows in sources.items():
        d=OUT/source;d.mkdir(mode=0o700);export(source,rows,d)
        result=screen(source,rows,d)
        summaries[source]={k:v for k,v in result.items() if k!="config"}
        print("C1_SOURCE_COMPLETE="+source,flush=True);print(json.dumps(summaries[source],indent=2),flush=True)
    receipt={"scope":"C1_DESCRIPTIVE_DEVELOPMENT_ONLY","script_sha256":sha(Path(__file__)),
       "source_sha256":{str(p.relative_to(ROOT)):h for p,h in PINS.items()},"files":{str(p.relative_to(OUT)):sha(p) for p in sorted(OUT.rglob("*")) if p.is_file()},
       "decisions":{k:v["decision"] for k,v in summaries.items()},"validation_payload_reads":0,"new_data_downloads":0,"rgb_reads":0,"gpu_calls":0,"provider_calls":0}
    dump(OUT/"receipt.json",receipt);print("C1_DEV_RECEIPT_SHA256="+sha(OUT/"receipt.json"))
    print("C1_DEV_COMPLETE=true")
if __name__=="__main__":main()
