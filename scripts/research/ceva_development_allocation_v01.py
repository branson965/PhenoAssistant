"""First CEVA feasibility screen on already-exposed Arabidopsis middle frames.

This is NOT the full rollout method, published active-inference reproduction,
confirmatory test or claim-resolution evaluation. Fixed technical contrast
portfolios, cross-genotype fits, shared correction, no held-out data or GPU.
"""
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
import os
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from scripts.research import phase8_saved_prediction_credibility as prev
from scripts.research import ceva_statistical_core_v01 as core
OUT=prev.ST/"ceva_development_allocation_v0.1.json"
CORE_SHA="5443347df5a1ad23431e7c24ece1f1a44d2aa52e982358907561b9df49e0c35a"
COST=np.array([2,1])
BUDGETS=(24,36,48)
METHODS=("audit_only_optimized","random_pilot","residual_risk_pilot","claim_variance_independent","claim_variance_joint","robust_joint_variance")
def stable(s): return hashlib.sha256(s.encode()).hexdigest()

def ridge(x,y,z):
    center=x.mean(axis=0)
    scale=np.maximum(x.std(axis=0),1e-8)
    a=(x-center)/scale; b=(z-center)/scale
    return y.mean(axis=0)+b@np.linalg.solve(a.T@a+np.eye(a.shape[1]),a.T@(y-y.mean(axis=0)))

def load():
    prev.checked(prev.ST/"ceva_statistical_core_synthetic_v0.1.json",CORE_SHA)
    rows=[r for r in prev.gather() if r["cohort"]=="arabidopsis" and r["applicable"] and r["time_bin"]=="middle"]
    rows.sort(key=lambda r:(r["genotype"],r["replicate"]))
    if len(rows)!=63 or len({(r["genotype"],r["replicate"]) for r in rows})!=63: raise ValueError("development plant inventory")
    manifest=prev.checked(prev.ST/prev.SOURCES[2][1]/"manifest.json",prev.SOURCES[2][4])
    dims={c["case"]:np.prod(c["dimensions"]) for c in manifest["cases"]}
    f=[];y=[];x=[];groups=[]
    for r in rows:
        m=r["metrics"]
        if not m or not m["structurally_accepted"]: raise ValueError("development metric missing")
        f.append([r["foreground_fraction"],m["predicted_instances"]])
        y.append([m["reference_union_area_px"]/dims[r["case"]],m["reference_instances"]])
        x.append([r["score_mean"],r["score_min"],r["foreground_fraction"],r["overlap_fraction"],m["predicted_instances"]])
        groups.append(r["genotype"])
    f,y,x=map(lambda v:np.asarray(v,float),(f,y,x))
    if not all(np.isfinite(v).all() for v in (f,y,x)) or np.any(y<0) or np.any(y>np.array([1.,31.])): raise ValueError("invalid development data")
    if len(set(groups))!=21 or any(groups.count(g)!=3 for g in set(groups)): raise ValueError("expected three plants per genotype")
    return f,y,x,np.array(groups)

def fit(f,y,x,groups,tr,te):
    # Out-of-group residuals for covariance and heteroscedastic error scale.
    residual=y-f; err=np.zeros((len(tr),2))
    for g in sorted(set(groups[tr])):
        a=tr[groups[tr]!=g]; b=groups[tr]==g
        err[b]=residual[tr[b]]-ridge(x[a],residual[a],x[tr[b]])
    proxy=np.clip(f[te]+ridge(x[tr],residual[tr],x[te]),0,[1.,31.])
    base=np.maximum(np.mean(err**2,axis=0),[1e-8,1e-4])
    var=np.exp(np.clip(ridge(x[tr],np.log(err**2+base*.1),x[te]),-20,10))
    var=np.clip(var,base*.1,base*10)
    # Rescale geometric error prediction to development mean square.
    var*=base/np.maximum(var.mean(axis=0),1e-12)
    rho=float(np.clip(np.corrcoef(err.T)[0,1],-.9,.9)) if np.all(err.std(axis=0)>1e-10) else 0.
    # Fixed shrinkage, not tuned on target groups.
    rho*=.5
    cov=np.zeros((len(te),2,2)); cov[:,0,0]=var[:,0]; cov[:,1,1]=var[:,1]
    cov[:,0,1]=cov[:,1,0]=rho*np.sqrt(var[:,0]*var[:,1])
    scale=np.maximum(y[tr].std(axis=0),[.01,1.])
    return proxy,cov,scale,rho

def weights(strata,scale):
    n=len(strata); w=np.zeros((4,n,2))
    for j in range(2):
        w[j,:,j]=np.where(strata==0,-1/sum(strata==0),1/sum(strata==1))
        w[j+2,:,j]=1/n
    return w,w/np.array([scale[0],scale[1],scale[0],scale[1]])[:,None,None]

def allocation_cost(a): return sum(n*COST[j] for (h,j),n in a.items())

def variance(cov,mask,strata,a,wn):
    """Expected design variance surrogate; independent units, zero mean errors."""
    total=0.
    for (h,j),n in a.items():
        ix=np.flatnonzero((strata==h)&~mask[:,j]); M=len(ix)
        if M<n or n<1: raise ValueError("invalid design")
        total+=M*(1-n/M)/n*np.sum(wn[:,ix,j]**2*cov[ix,j,j])
    return float(total/len(wn))

def conditional(cov,mask,i,js):
    c=cov.copy(); m=mask.copy()
    # Condition unobserved measurement on known Gaussian residual, no truth used.
    for j in js:
        k=1-j
        if not m[i,k] and c[i,j,j]>1e-15:
            c[i,k,k]=max(0.,c[i,k,k]-c[i,k,j]**2/c[i,j,j])
        c[i,j,:]=0; c[i,:,j]=0; m[i,j]=True
    return c,m

def audit_only(cov,strata,wn,budget):
    keys=[(h,j) for h in (0,1) for j in (0,1)]
    sizes=[int(sum(strata==h)) for h,j in keys]
    mask=np.zeros((len(strata),2),bool)
    best=None
    for ns in itertools.product(*(range(2,M+1) for M in sizes)):
        a=dict(zip(keys,ns)); cost=allocation_cost(a)
        if cost>budget: continue
        v=variance(cov,mask,strata,a,wn)
        item=(v,-cost,ns)
        if best is None or item<best[0]: best=(item,a)
    if best is None: raise ValueError("unaffordable audit")
    return best[1]

def schedule(method,cov,strata,wn,budget,rng):
    n=len(strata)
    if method=="audit_only_optimized": return [],audit_only(cov,strata,wn,budget)
    a={(h,j):2 for h in (0,1) for j in (0,1)}
    remain=budget-allocation_cost(a)
    mask=np.zeros((n,2),bool)
    independent=cov.copy(); independent[:,0,1]=independent[:,1,0]=0
    cs=[independent if method=="claim_variance_independent" else cov.copy()]
    if method=="robust_joint_variance":
        cs.append(independent)
    actions=[]
    while remain>0:
        candidates=[]
        for i in range(n):
            for js in ((0,),(1,),(0,1)):
                cost=int(COST[list(js)].sum())
                if cost>remain or any(mask[i,j] or np.sum((strata==strata[i])&~mask[:,j])<=a[strata[i],j] for j in js): continue
                candidates.append((i,js,cost))
        if not candidates: break
        if method=="random_pilot":
            # Sample a single unrevealed cell uniformly; no accidental
            # joint-action preference from duplicated menu entries.
            single=[v for v in candidates if len(v[1])==1]
            chosen=single[int(rng.integers(len(single)))]
        elif method=="residual_risk_pilot":
            chosen=max(candidates,key=lambda z:(sum(cs[0][z[0],j,j]*np.sum(wn[:,:,j]**2) for j in z[1])/z[2],-z[0],-len(z[1])))
        else:
            before=[variance(c,mask,strata,a,wn) for c in cs]
            def value(z):
                i,js,cost=z
                after=[variance(*conditional(c,mask,i,js),strata,a,wn) for c in cs]
                return min((b-v)/cost for b,v in zip(before,after))
            chosen=max(candidates,key=lambda z:(value(z),-z[0],-len(z[1])))
        i,js,cost=chosen
        updates=[conditional(c,mask,i,js) for c in cs]
        cs=[z[0] for z in updates]; mask=updates[0][1]
        actions.append((i,js)); remain-=cost
    return actions,a

def evaluate(proxy,cov,y,strata,w,actions,a,priorities):
    p=np.full_like(y,np.nan)
    g=proxy.copy()
    # Policy never receives unrevealed values. This development simulation
    # retrieves only cells from the preselected action schedule.
    for i,js in actions:
        for j in js: p[i,j]=y[i,j]
    # Identical proxy conditioning for all pilot policies, even the
    # independent acquisition ablation; isolates acquisition scoring.
    for i in range(len(y)):
        known=np.flatnonzero(np.isfinite(p[i]))
        if len(known)==1:
            j=int(known[0]); k=1-j
            g[i,k]+=cov[i,k,j]/max(cov[i,j,j],1e-15)*(p[i,j]-g[i,j])
    g=np.clip(g,0,[1.,31.])
    pools=core.plan(p,strata,a)
    ix=np.concatenate([cells[np.argsort(priorities[cells],kind="stable")[:n]] for cells,n in pools]).astype(int)
    r=core.estimate(g,p,strata,a,w,ix,y.ravel()[ix],np.zeros_like(y),np.broadcast_to([1.,31.],y.shape))
    cost=int(np.sum(np.isfinite(p)*COST)+sum(COST[ix%2]))
    return r,cost

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(); p.add_argument("--repeats",type=int,default=64); args=p.parse_args()
    if args.repeats<16 or OUT.exists(): raise ValueError("minimum 16 repeats; preserve output")
    f,y,x,groups=load()
    names=sorted(set(groups),key=lambda g:stable("ceva-fold-v01:"+g))
    records=[]
    for fold in range(3):
        held=names[fold*7:(fold+1)*7]
        te=np.flatnonzero(np.isin(groups,held)); tr=np.flatnonzero(~np.isin(groups,held))
        proxy,cov,scale,rho=fit(f,y,x,groups,tr,te)
        strata=np.isin(groups[te],held[3:]).astype(int)
        w,wn=weights(strata,scale)
        truth=np.einsum("kij,ij->k",w,y[te])
        s=np.array([scale[0],scale[1],scale[0],scale[1]])
        for budget in BUDGETS:
            rng=np.random.default_rng(20261129+100*fold+budget)
            priorities=rng.random((args.repeats,len(te)*2))
            for method in METHODS:
                errors=[]; costs=[]; coverage=[]; width=[]
                srng=np.random.default_rng(20261201+100*fold+budget)
                fixed=None if method=="random_pilot" else schedule(method,cov,strata,wn,budget,srng)
                for rep in range(args.repeats):
                    actions,a=fixed if fixed is not None else schedule(method,cov,strata,wn,budget,srng)
                    r,cost=evaluate(proxy,cov,y[te],strata,w,actions,a,priorities[rep])
                    if cost>budget: raise AssertionError("budget exceeded")
                    errors.append((r["point"]-truth).tolist()); costs.append(cost)
                    coverage.append(((r["normal95_lo"]<=truth)&(r["normal95_hi"]>=truth)).tolist())
                    width.append((r["bounded_hi"]-r["bounded_lo"]).tolist())
                err=np.asarray(errors)
                records.append({"fold":fold,"held_genotypes":held,"plants":len(te),"budget":budget,"method":method,"rho":rho,
                    "train_scales":scale.tolist(),"mean_cost":float(np.mean(costs)),"max_cost":max(costs),
                    "rmse":np.sqrt(np.mean(err**2,axis=0)).tolist(),"normalized_mse":float(np.mean((err/s)**2)),
                    "normal_marginal_coverage_descriptive":np.mean(coverage,axis=0).tolist(),
                    "mean_bounded_width":np.mean(width,axis=0).tolist(),
                    "paired_errors":errors,"realized_costs":costs})
        print("DEVELOPMENT_FOLD_COMPLETE="+str(fold),flush=True)
    summaries=[]
    for budget in BUDGETS:
        for method in METHODS:
            rr=[r for r in records if r["budget"]==budget and r["method"]==method]
            summaries.append({"budget":budget,"method":method,"equal_fold_normalized_rmse":float(np.sqrt(np.mean([r["normalized_mse"] for r in rr]))),
                "mean_cost":float(np.mean([r["mean_cost"] for r in rr]))})
    report={"scope":"EXPLORATORY_ALLOCATION_SURROGATE_ON_EXPOSED_DEVELOPMENT_ONLY","seed":20261129,
        "source_report_sha256":prev.SOURCES[2][3],"core_receipt_sha256":CORE_SHA,"script_sha256":prev.sha(Path(__file__)),
        "repeats":args.repeats,"summaries":summaries,"records":records,
        "limitations":["63 exposed plants, one middle frame each; technical pooled contrasts, not biological hypotheses.",
        "Three fixed held-genotype folds, repeats share specimens; no independent performance inference.",
        "Additive hypothetical annotation costs, no real annotation timing.",
        "Variance surrogate with independent units and covariance hedging, not full CEVA claim-utility rollout.",
        "Audit-only optimizes allocation under same predicted variances, not a faithful published active-inference implementation.",
        "Only normal marginal coverage diagnostic; no reliable verdict or SOTA claim."],"gpu_calls":0,"provider_calls":0}
    with OUT.open("x") as h: json.dump(report,h,indent=2,allow_nan=False);h.write("\n")
    print(json.dumps(summaries,indent=2))
    print("CEVA_DEVELOPMENT_ALLOCATION_SHA256="+prev.sha(OUT))
    print("CEVA_DEVELOPMENT_ALLOCATION_COMPLETE=true")
if __name__=="__main__":main()
