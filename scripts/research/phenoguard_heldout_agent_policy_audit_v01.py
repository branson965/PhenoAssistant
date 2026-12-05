"""Held-out policy audit on externally archived synthetic power cohort. No external code execution."""
import csv,gzip,hashlib,io,json,math,sys,urllib.request
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path
import numpy as np
from scipy.stats import beta,norm,t
import scipy
REV="c96aaefc2efb3a55d8d74d6157e96129b4a57309"
PROTOCOL="9c7b7915f3f33d6ccafba9f9ad2b3cfbf40b86e7"
MANIFEST="0308fea0df3192223bb47521ed771824a377fdee"
REPO="Davidvandijcke/inference_after_coding_agents_replication"
THRESHOLDS=(0,.001,.002,.005,.01,.015,.02,.025,.03,.04,.05)
FILES={
"originals.csv":("data/agent_runs/power_luna_login/originals.csv","584052cfd6aa44252ad08ea78fe1ed62bd7dad32",16625),
"sessions.jsonl.gz":("data/agent_runs/power_luna_login/sessions.jsonl.gz","351fa3369bf66a8ced07e8ed6f324819f10e141b",21384012),
"program_draws.csv.gz":("data/intermediate/04_power/program_draws.csv.gz","952aa48fc259fb1f6252bf8ecfaa7bad9092bcb5",19208076)}
# Full hash is verified by the manifest from the pinned source tree.
FILES["program_draws.csv.gz"]=("data/intermediate/04_power/program_draws.csv.gz","952aa48fc259fb1f6252bf8ecfaa7bad9092bcb5",19208076)
def need(c,m):
    if not c:raise RuntimeError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def obtain(root,name,path,expected,size):
    p=root/name
    if not p.exists():
        p.parent.mkdir(parents=True,exist_ok=True)
        url=f"https://raw.githubusercontent.com/{REPO}/{REV}/{path}"
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PhenoGuard-heldout-audit"}),timeout=120) as f:
            b=f.read(size+1)
        need(len(b)==size and blob(b)==expected,"download integrity "+name)
        with p.open("xb") as f:f.write(b)
    b=p.read_bytes();need(len(b)==size and blob(b)==expected,"cache integrity "+name)
    return p
def reference(p):
    a=np.genfromtxt(p,delimiter=",",names=True,dtype=float,encoding="utf-8")
    need(len(a)==2000,"dataset size")
    site,T,y=[a[k] for k in ("site","treatment","employed_m12")]
    need(np.isfinite(np.column_stack((site,T,y))).all() and set(site)=={1,2,3,4} and set(T)<={0,1} and set(y)<={0,1},"design")
    X=np.column_stack([np.ones(len(y)),T,*[(site==s).astype(float) for s in (2,3,4)]])
    inv=np.linalg.inv(X.T@X);coef=inv@X.T@y;e=y-X@coef;h=np.einsum("ij,jk,ik->i",X,inv,X)
    V=inv@((X*(e**2/(1-h))[:,None]).T@X)@inv
    need(V[1,1]>0,"variance")
    return float(2*t.sf(abs(coef[1]/np.sqrt(V[1,1])),len(y)-X.shape[1]))
def z(p,cap):
    if cap==5:p=min(1-1e-10,max(1e-300,p))
    else:p=max(2.2e-16,p)
    return min(cap,float(norm.ppf(1-p/2))) if p<1 else 0.
def metrics(u,r):
    raw=(u<=.05)==(r<=.05);dz=abs(z(u,10)-z(r,10))
    return {"raw":raw,"strict":raw and dz<.5,"numeric_agreement":math.exp(-abs(z(u,5)-z(r,5)))}
def bounds(x,n,tail):
    return [0. if x==0 else float(beta.ppf(tail,x,n-x+1)),1. if x==n else float(beta.ppf(1-tail,x+1,n-x))]
def rate(p,threshold):
    return int(np.sum(p<=threshold)) if threshold>0 else 0
def policy(a):
    n=2000;cal=a[0,:n];null=a[0,n:];eff=a[1,n:]
    chosen=0.
    for q in THRESHOLDS[1:]:
        if bounds(rate(cal,q),n,.05/(200*11))[1]<=.05:chosen=q
    k0,k1=rate(null,chosen),rate(eff,chosen);tail=.05/(200*2*2)
    b0,b1=([0.,0.],[0.,0.]) if chosen==0 else (bounds(k0,n,tail),bounds(k1,n,tail))
    return {"threshold":chosen,"calibration_null_count":rate(cal,chosen),"null_count":k0,"effect_count":k1,"null_interval":b0,"effect_interval":b1,"size_certified":b0[1]<=.06,"nominal_null_count":rate(null,.05),"nominal_effect_count":rate(eff,.05)}
def selftest():
    need(metrics(.01,.01)=={"raw":True,"strict":True,"numeric_agreement":1.},"identity")
    need(not metrics(.01,.2)["raw"],"decision")
    a=np.ones((2,4000));a[1]=.0001
    r=policy(a);need(r["threshold"]==.05 and r["effect_count"]==2000 and r["null_count"]==0,"policy")
    a[0]=0.;r=policy(a);need(r["threshold"]==0 and r["effect_interval"]==[0.,0.],"abstain")
    print("SELFTEST_PASS=true",flush=True)
def metadata(root,manifest):
    b=manifest.read_bytes();need(blob(b)==MANIFEST,"manifest blob");m=json.loads(b)
    need(m["revision"]==REV and [x["slot"] for x in m["files"]]==list(range(200)),"manifest identity")
    p=obtain(root,"originals.csv",*FILES["originals.csv"])
    a=list(csv.DictReader(io.StringIO(p.read_text())))
    need(len(a)==200 and {int(x["slot"]) for x in a}==set(range(200)),"metadata")
    candidate={int(x["slot"]):x for x in a if x["lead_family"]=="primary" and x["lead_type"]=="ate" and x["lead_outcome"]=="employed" and x["lead_followup"]=="12"}
    need(len(candidate)==165 and sum(x["arm"]=="moderate" for x in candidate.values())==70,"metadata cohort")
    return a,candidate,m["files"]
def prepare(root,manifest):
    _,candidate,m=metadata(root,manifest)
    for name in ("sessions.jsonl.gz","program_draws.csv.gz"):
        obtain(root,name,*FILES[name]);print("ARCHIVE_VERIFIED",name,flush=True)
    def one(s):
        x=m[s];return obtain(root,f"original_data/{s}.csv",x["path"],x["blob"],x["bytes"])
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i,_ in enumerate(ex.map(one,sorted(candidate)),1):
            if i%25==0:print("TRIAL_FILES_VERIFIED",i,flush=True)
    print("PREPARE_PASS=true",flush=True)
def audit(root,manifest):
    selftest();a,candidate,m=metadata(root,manifest)
    originals={}
    p=obtain(root,"sessions.jsonl.gz",*FILES["sessions.jsonl.gz"])
    with gzip.open(p,"rt",encoding="utf-8") as f:
        for line in f:
            r=json.loads(line)
            if r["role"]=="original" and r["record"]=="result":
                s=int(r["slot"]);need(s not in originals,"duplicate original");originals[s]=r
    need(set(originals)==set(range(200)),"session coverage")
    usable={s for s,r in originals.items() if r["p_value"] is not None}
    need(usable==set(range(200))-{36,47},"usable coverage")
    draw=np.full((200,2,4000),np.nan)
    p=obtain(root,"program_draws.csv.gz",*FILES["program_draws.csv.gz"])
    n=0
    with gzip.open(p,"rt",encoding="utf-8",newline="") as f:
        rd=csv.DictReader(f);need(rd.fieldnames==["slot","effect","j","p_value"],"draw header")
        for r in rd:
            s,j=int(r["slot"]),int(r["j"]);e=r["effect"];v=float(r["p_value"])
            need(s in usable and 0<=j<4000 and e in ("no","yes") and math.isfinite(v) and 0<=v<=1,"draw value")
            k=int(e=="yes");need(np.isnan(draw[s,k,j]),"duplicate draw");draw[s,k,j]=v;n+=1
    need(n==1584000 and np.isfinite(draw[sorted(usable)]).all(),"draw coverage")
    rows=[]
    for x in sorted(a,key=lambda x:int(x["slot"])):
        s=int(x["slot"]);rec={"slot":s,"arm":x["arm"],"candidate":s in candidate,"usable":s in usable,"status":"OUTSIDE_TARGET"}
        if s in candidate:
            o=originals[s];need(o["session_id"]==x["session_id"] and int(o["seed"])==int(x["seed"]),"original join")
            if s not in usable:rec["status"]="PROGRAM_FAILURE"
            else:
                v=float(o["p_value"]);need(math.isfinite(v) and 0<=v<=1,"original p")
                q=m[s];d=root/f"original_data/{s}.csv";need(d.exists(),"run prepare first")
                need(d.stat().st_size==q["bytes"] and blob(d.read_bytes())==q["blob"],"trial integrity")
                ref=reference(d)
                rec.update(status="METADATA_ALIGNED_ONLY",agent_p=v,reference_p=ref,**metrics(v,ref),**policy(draw[s]))
        rows.append(rec)
    result={}
    for arm in ("moderate","strong"):
        r=[x for x in rows if x["arm"]==arm and x["status"]=="METADATA_ALIGNED_ONLY"]
        certified=[x for x in r if x["size_certified"]]
        levels=[]
        for v in sorted(x["numeric_agreement"] for x in r):
            if not levels or v-levels[-1]>1e-9:levels.append(v)
        comp=rev=comp_nonzero=rev_nonzero=0;examples=[]
        for x,y in combinations(certified,2):
            if abs(x["numeric_agreement"]-y["numeric_agreement"])<=1e-9:continue
            hi,lo=(x,y) if x["numeric_agreement"]>y["numeric_agreement"] else (y,x)
            separated=hi["effect_interval"][1]<lo["effect_interval"][0] or lo["effect_interval"][1]<hi["effect_interval"][0]
            if not separated:continue
            comp+=1;nonzero=hi["threshold"]>0 and lo["threshold"]>0
            comp_nonzero+=nonzero
            if hi["effect_interval"][1]<lo["effect_interval"][0]:
                rev+=1;rev_nonzero+=nonzero
                if len(examples)<10:examples.append({"higher_agreement_slot":hi["slot"],"lower_agreement_slot":lo["slot"]})
        result[arm]={"candidates":len(r),"distinct_score_levels_1e-9":len(levels),"ordering_gate":len(r)>=10 and len(levels)>=5,"raw_failures":sum(not x["raw"] for x in r),"strict_failures":sum(not x["strict"] for x in r),"size_certified":len(certified),"abstaining":sum(x["threshold"]==0 for x in r),"comparable_pairs":comp,"reversed_pairs":rev,"comparable_nonabstaining_pairs":comp_nonzero,"reversed_nonabstaining_pairs":rev_nonzero,"example_pairs":examples}
    out={"scope":"METADATA_ALIGNED_FIXED_PROGRAM_DIAGNOSTIC_NOT_ADAPTIVE_AGENT_OR_BENCHMARK_VALIDITY","protocol":PROTOCOL,"source_revision":REV,"manifest_blob":MANIFEST,"runner_sha256":sha(Path(__file__)),"scipy":scipy.__version__,"numpy":np.__version__,"all_slots":200,"metadata_candidates":165,"usable_candidates":163,"archived_draws":n,"candidate_draws":163*8000,"summaries":result,"rows":rows,"new_model_calls":0,"external_programs_executed":0}
    b=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode();dest=root/"receipt.json"
    if dest.exists():need(dest.read_bytes()==b,"preserve previous receipt")
    else:
        with dest.open("xb") as f:f.write(b)
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2));print("RECEIPT_SHA256="+sha(dest))
if __name__=="__main__":
    mode,root,manifest=sys.argv[1:];root=Path(root);root.mkdir(parents=True,exist_ok=True)
    if mode=="prepare":prepare(root,Path(manifest))
    elif mode=="audit":audit(root,Path(manifest))
    else:raise ValueError("mode")
