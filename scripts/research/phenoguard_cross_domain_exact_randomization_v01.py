"""Exact randomized paired tests on synthetic interventions over public UCI measurements."""
import hashlib,io,json,sys,urllib.request,zipfile
from pathlib import Path
import numpy as np
from scipy.stats import norm,binomtest
import scipy
PROTOCOL="482339550d13070d384655ecd0c70d8146ee546b"
PRIOR="d703a5abae7db591a627157544db4691a53dd732d55fbf53d56807c2f0799bc3"
SOURCES={
 "airfoil":{"id":291,"url":"https://archive.ics.uci.edu/static/public/291/airfoil%2Bself%2Bnoise.zip","member":"airfoil_self_noise.dat","shape":[1503,6],"doi":"10.24432/C5VW2C"},
 "yacht":{"id":243,"url":"https://archive.ics.uci.edu/static/public/243/yacht%2Bhydrodynamics.zip","member":"yacht_hydrodynamics.data","shape":[308,7],"doi":"10.24432/C5XG7R"}}
R=2000
DELTAS=(0.,.3,.6,.9)
SCALE=1000000
def need(x,m):
    if not x:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,b):
    if p.exists():need(p.read_bytes()==b,"existing evidence differs: "+str(p))
    else:
        with p.open("xb") as f:f.write(b)
def jbytes(x):return (json.dumps(x,indent=2,allow_nan=False)+"\n").encode()
def read_source(root,name,download):
    s=SOURCES[name];p=root/(name+".zip")
    if not p.exists():
        need(download,"source not staged")
        with urllib.request.urlopen(urllib.request.Request(s["url"],headers={"User-Agent":"PhenoGuard-research"}),timeout=90) as f:b=f.read(2000001)
        need(len(b)<=2000000,"archive limit")
        # Only read the named member, never extract archive paths.
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            need(z.namelist().count(s["member"])==1,"expected member")
            need(z.getinfo(s["member"]).file_size<=1000000,"member limit")
        write(p,b)
    b=p.read_bytes();need(len(b)<=2000000,"archive limit")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        need(z.namelist().count(s["member"])==1 and z.getinfo(s["member"]).file_size<=1000000,"member integrity")
        raw=z.read(s["member"])
    a=np.loadtxt(io.BytesIO(raw),dtype=float)
    need(list(a.shape)==s["shape"] and np.isfinite(a).all(),"source shape and finite")
    return a,{"source":s,"archive_sha256":sha(b),"member_sha256":sha(raw),"archive_bytes":len(b),"member_bytes":len(raw),"license":"CC BY 4.0"}
def dist(d):
    a=np.zeros(1,dtype=np.int64)
    for v in d:a=np.concatenate((a-v,a+v))
    return np.abs(a)
def exact(d,sign,u):
    a=dist(d);obs=abs(int(sign@d));greater=int(np.sum(a>obs));equal=int(np.sum(a==obs))
    need(equal>0,"observed assignment absent")
    return (greater+u*equal)/len(a),(greater+equal)/len(a)
def z(p):
    p=min(1-1e-10,max(1e-300,p))
    return min(5.,float(norm.ppf(1-p/2)))
def selftest():
    for d in (np.array([1,2,3]),np.array([0,0,0]),np.array([1,1,1,1]),np.array([2,-7,3,0,1])):
        a=dist(d);n=len(a);prob=0.
        for v in np.unique(a):
            g=np.sum(a>v);e=np.sum(a==v)
            prob+=e/n*np.clip((.05*n-g)/e,0,1)
        need(abs(prob-.05)<1e-14,"exact randomized size")
        p,q=exact(d,np.ones(len(d),dtype=np.int64),.5);need(0<=p<=q<=1,"p bounds")
    print("EXACT_SIZE_SELFTEST_PASS=true",flush=True)
def trial(a,sid):
    rng=np.random.default_rng([20261205,sid,0]);idx=rng.permutation(len(a));n=len(a)//2;train,test=a[idx[:n]],a[idx[n:]]
    mean=train[:,:-1].mean(0);sd=train[:,:-1].std(0);sd[sd==0]=1
    ym=float(train[:,-1].mean());ys=float(train[:,-1].std());need(ys>0,"constant outcome")
    design=lambda x:np.column_stack([np.ones(len(x)),(x[:,:-1]-mean)/sd])
    coef=np.linalg.lstsq(design(train),(train[:,-1]-ym)/ys,rcond=None)[0]
    y=(test[:,-1]-ym)/ys;pred=design(test)@coef
    r2=1-float(np.sum((y-pred)**2)/np.sum((y-y.mean())**2))
    yq=np.rint(SCALE*y).astype(np.int64);pq=np.rint(SCALE*pred).astype(np.int64)
    need(np.max(np.abs(yq))+np.max(np.abs(pq))<10**12,"integer safety")
    rng=np.random.default_rng([20261205,sid,1]);pvals=np.empty((len(DELTAS),R,2,2))
    for i in range(R):
        k=rng.choice(len(test),24,replace=False).reshape(12,2)
        s=(2*rng.integers(0,2,12,dtype=np.int64)-1)
        u=float(rng.random())
        raw=yq[k[:,0]]-yq[k[:,1]];adjust=pq[k[:,0]]-pq[k[:,1]]
        for j,delta in enumerate(DELTAS):
            d=raw+s*int(round(delta*SCALE))
            pvals[j,i,0]=exact(d,s,u)
            pvals[j,i,1]=exact(d-adjust,s,u)
    summaries=[]
    for j,delta in enumerate(DELTAS):
        p=pvals[j];a0=p[:,0,0]<=.05;a1=p[:,1,0]<=.05
        gain=int(np.sum(a1&~a0));loss=int(np.sum(a0&~a1))
        pv=float(binomtest(gain,gain+loss,.5).pvalue) if gain+loss else 1.
        agreement=float(np.mean([np.exp(-abs(z(x)-z(y))) for x,y in p[:,:,0]]))
        summaries.append({"delta":delta,"trials":R,"raw_reject":int(a0.sum()),"adjusted_reject":int(a1.sum()),"gain":gain,"loss":loss,"paired_gain_pp":100*(gain-loss)/R,"mcnemar_p":pv,"bonferroni6_p":min(1.,6*pv) if delta else None,"mean_numeric_agreement":agreement,"raw_reference_score_gap":1-agreement,"adjusted_reference_score_gap":agreement-1,"nonrandomized_raw_reject":int(np.sum(p[:,0,1]<=.05)),"nonrandomized_adjusted_reject":int(np.sum(p[:,1,1]<=.05))})
    return {"training_rows":n,"heldout_rows":len(test),"heldout_r2":r2,"training_y_sd":ys,"summaries":summaries},pvals
def main(root,prior,mode):
    need(sha(prior.read_bytes())==PRIOR,"prior common-data receipt")
    root.mkdir(parents=True,exist_ok=True)
    data={};source={}
    for name in SOURCES:data[name],source[name]=read_source(root,name,mode=="prepare")
    lock=jbytes({"protocol":PROTOCOL,"sources":source})
    if mode=="prepare":
        write(root/"source_lock.json",lock);print("SOURCE_LOCK_SHA256="+sha(lock));print(lock.decode());return
    need(mode=="audit" and (root/"source_lock.json").read_bytes()==lock,"source lock")
    selftest();results={}
    for name,s in SOURCES.items():
        result,p=trial(data[name],s["id"]);results[name]=result
        buf=io.BytesIO();np.save(buf,p,allow_pickle=False);b=buf.getvalue();write(root/(name+".pvalues.npy"),b);result["pvalues_sha256"]=sha(b)
        print("DOMAIN_COMPLETE="+name,flush=True)
    out={"scope":"SEMI_SYNTHETIC_CROSS_DOMAIN_FIXED_TEST_NOT_AGENT_BENCHMARK","protocol":PROTOCOL,"source_lock_sha256":sha(lock),"prior_receipt":PRIOR,"runner_sha256":sha(Path(__file__).read_bytes()),"numpy":np.__version__,"scipy":scipy.__version__,"pairs_per_trial":12,"assignments_enumerated":4096,"results":results,"new_model_calls":0}
    b=jbytes(out);write(root/"receipt.json",b);print(b.decode());print("CROSS_DOMAIN_SHA256="+sha(b))
if __name__=="__main__":
    mode,root,prior=sys.argv[1:];main(Path(root),Path(prior),mode)
