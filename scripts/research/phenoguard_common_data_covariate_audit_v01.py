"""Common-data fixed covariate comparison; no source agent code execution."""
import hashlib,json,sys,urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import numpy as np
from scipy.stats import t,norm,binomtest
import scipy
REV="c96aaefc2efb3a55d8d74d6157e96129b4a57309"
PROTOCOL="7cd29f52441517613498f7e8ed329810c1077d79"
PRIMARY="b41b520256e9965c82eae3ad2e3937a1f1adec97bb534c17cbef0f6718c0f72e"
CONCENTRATION="c78725c13b58fa5026c1c7edf336fa2b0cdd8ba9c3eb829605158beb1c7fd5b9"
B=999
NAMES=("site_t","baseline_t","full_t","full_normal")
R_NAMES=NAMES[:3]
BASE=("age","female","parent","household_size","employed_baseline","earnings_baseline","months_unemployed_baseline")
def need(c,m):
    if not c:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def manifest(p,expected,n):
    b=p.read_bytes();need(blob(b)==expected,"manifest blob");a=json.loads(b)
    need(a["revision"]==REV and [x["slot"] for x in a["files"]]==list(range(n)),"manifest coverage")
    return a["files"]
def obtain(root,cohort,q):
    path=root/("original_data" if cohort=="power" else "null_original_data")/f"{q['slot']}.csv"
    if path.exists():b=path.read_bytes()
    else:
        url="https://raw.githubusercontent.com/Davidvandijcke/inference_after_coding_agents_replication/"+REV+"/"+q["path"]
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PhenoGuard-common-data"}),timeout=90) as f:b=f.read(q["bytes"]+1)
        need(len(b)==q["bytes"] and blob(b)==q["blob"],"download integrity")
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:f.write(b)
    need(len(b)==q["bytes"] and blob(b)==q["blob"],"source integrity")
    return path
def designs(path):
    a=np.genfromtxt(path,delimiter=",",names=True,dtype=float,encoding="utf-8")
    need(len(a)==2000,"participants")
    site,T,y=[a[k] for k in ("site","treatment","employed_m12")]
    need(set(site)=={1,2,3,4} and set(T)=={0,1} and set(y)<={0,1} and len(set(a["participant_id"]))==2000,"trial design")
    groups=[np.flatnonzero(site==s) for s in (1,2,3,4)]
    need(all(int(T[g].sum())==len(g)//2 for g in groups),"assignment design")
    siteX=np.column_stack([np.ones(len(y)),*[(site==s).astype(float) for s in (2,3,4)]])
    need(set(a["education"])=={1,2,3,4},"education levels")
    full=np.column_stack([siteX,*[a[k] for k in BASE],*[(a["education"]==s).astype(float) for s in (2,3,4)]])
    cov=[siteX,np.column_stack([siteX,a["employed_baseline"]]),full]
    need(all(np.isfinite(x).all() for x in cov),"finite")
    return T,y,groups,cov
def hc2(T,y,C):
    # Scale covariates for numerical stability; intercept and treatment coefficient unchanged.
    C=C.copy()
    for j in range(1,C.shape[1]):
        sd=C[:,j].std();need(sd>0,"constant covariate");C[:,j]=(C[:,j]-C[:,j].mean())/sd
    X=np.column_stack([C[:,0],T,C[:,1:]])
    Q,R=np.linalg.qr(X,mode="reduced");need(np.linalg.matrix_rank(R)==R.shape[0],"rank")
    invR=np.linalg.inv(R);b=invR@Q.T@y;e=y-X@b;h=np.sum(Q*Q,axis=1)
    need(np.all(h<1),"leverage")
    influence=(invR@Q.T)[1];se=float(np.sqrt(np.sum(influence**2*e**2/(1-h))))
    need(se>0,"variance");z=float(b[1]/se)
    return {"estimate":float(b[1]),"se":se,"t":float(2*t.sf(abs(z),len(y)-X.shape[1])),"normal":float(2*norm.sf(abs(z)))}
def numeric(p,q):
    f=lambda x:min(5.,float(norm.ppf(1-min(1-1e-10,max(1e-300,x))/2)))
    return float(np.exp(-abs(f(p)-f(q))))
def randomization(T,y,groups,cov,seed):
    res=[]
    for C in cov:
        Q,_=np.linalg.qr(C,mode="reduced")
        res.append(y-Q@(Q.T@y))
    R=np.column_stack(res);obs=np.abs(T@R)
    rng=np.random.default_rng(seed);stat=np.zeros((B,3))
    for g in groups:
        k=int(T[g].sum());need(0<k<len(g),"stratum")
        # Independent uniform subsets, shared by all fixed statistics.
        pick=np.argpartition(rng.random((B,len(g))),k-1,axis=1)[:,:k]
        stat+=R[g][pick].sum(axis=1)
    return ((1+np.sum(np.abs(stat)>=obs[None,:]-1e-10,axis=0))/(B+1)).tolist()
def main(root,pm,nm,mode):
    need(sha((root/"receipt.json").read_bytes())==PRIMARY and sha((root/"concentration.receipt.json").read_bytes())==CONCENTRATION,"prior evidence")
    power=manifest(pm,"0308fea0df3192223bb47521ed771824a377fdee",200)
    null=manifest(nm,"308d1f15fe3ce109823fa7d11980b55e8756f567",100)
    items=[("null",q) for q in null]+[("power",q) for q in power]
    if mode=="prepare":
        with ThreadPoolExecutor(max_workers=4) as ex:
            for i,_ in enumerate(ex.map(lambda item:obtain(root,*item),items),1):
                if i%50==0:print("VERIFIED_DATASETS="+str(i),flush=True)
        print("PREPARE_PASS=true");return
    need(mode=="audit","mode")
    prior=json.loads((root/"receipt.json").read_bytes());old={x["slot"]:x for x in prior["rows"] if x["status"]=="METADATA_ALIGNED_ONLY"}
    parity_map={0:"site_t",3:"site_t",98:"baseline_t",106:"full_normal",110:"baseline_t",114:"baseline_t",11:"full_t"}
    rows=[];parity=[]
    for i,(cohort,q) in enumerate(items,1):
        slot=q["slot"];p=obtain(root,cohort,q);T,y,g,C=designs(p)
        fit=[hc2(T,y,x) for x in C]
        pv=dict(zip(NAMES,[fit[0]["t"],fit[1]["t"],fit[2]["t"],fit[2]["normal"]]))
        rp=dict(zip(R_NAMES,randomization(T,y,g,C,[20261205,0 if cohort=="null" else 1,slot])))
        arm="null" if cohort=="null" else "strong" if slot%2 else "moderate"
        rows.append({"slot":slot,"arm":arm,"hc2":pv,"randomization":rp,"fits":fit})
        if cohort=="power" and slot in parity_map:
            k=parity_map[slot];u=old[slot]["agent_p"];err=abs(pv[k]-u)
            parity.append({"slot":slot,"method":k,"archived":u,"reconstructed":pv[k],"abs_error":err,"pass":err<=1e-10+1e-6*abs(u)})
        if i%25==0:print("AUDITED_DATASETS="+str(i),flush=True)
    need(len(rows)==300 and len(parity)==7,"coverage")
    summaries={}
    for arm in ("null","moderate","strong"):
        r=[x for x in rows if x["arm"]==arm];need(len(r)==100,"arm")
        out={}
        for kind,names in (("hc2",NAMES),("randomization",R_NAMES)):
            ref=names[0];base=np.array([x[kind][ref]<=.05 for x in r])
            d={}
            for method in names:
                a=np.array([x[kind][method]<=.05 for x in r]);gain=int(np.sum(a&~base));loss=int(np.sum(base&~a))
                d[method]={"reject":int(a.sum()),"gain":gain,"loss":loss,"paired_delta_pp":gain-loss,"mean_numeric_agreement":float(np.mean([numeric(x[kind][method],x[kind][ref]) for x in r])),"mcnemar_p":float(binomtest(gain,gain+loss,.5).pvalue) if gain+loss else 1.}
                if kind=="randomization" and method!=ref:d[method]["bonferroni6_p"]=min(1.,6*d[method]["mcnemar_p"])
            out[kind]=d
        summaries[arm]=out
    out={"scope":"POST_RESULT_FIXED_SPECIFICATION_COMMON_DATA_NOT_AGENT_OR_BENCHMARK_CONFIRMATION","protocol":PROTOCOL,"prior_receipt":PRIMARY,"concentration_receipt":CONCENTRATION,"runner_sha256":sha(Path(__file__).read_bytes()),"numpy":np.__version__,"scipy":scipy.__version__,"datasets":300,"randomizations_per_dataset":B,"parity":parity,"summaries":summaries,"rows":rows,"external_programs_executed":0,"new_model_calls":0}
    b=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode();p=root/"common_data.receipt.json"
    if p.exists():need(p.read_bytes()==b,"preserve previous receipt")
    else:
        with p.open("xb") as f:f.write(b)
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2));print("COMMON_DATA_SHA256="+sha(b))
if __name__=="__main__":
    mode,root,pm,nm=sys.argv[1:];main(Path(root),Path(pm),Path(nm),mode)
