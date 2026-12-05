"""Single development-only follow-up to the negative CEVA v0.1 screen.

Tests audit-aware allocation and within-genotype residual transfer, not full
claim-resolution, novel statistical inference, or a published-method replay.
Only the 63 previously exposed middle-frame plants. No GPU/provider calls.
"""
from __future__ import annotations
import argparse
import json
import os
import sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from scripts.research import ceva_development_allocation_v01 as d
from scripts.research import ceva_statistical_core_v01 as core

OUT=d.prev.ST/"ceva_adaptive_transfer_v0.2.json"
OLD="1a0b3d72f05d1efc73beabe0568560c1ad5ff4f6ac04f9fc0c102227dbe72be1"
DIAG="959cb849160354ef35da2134091cd43eb431a5f3991d22c3c3475d7b276fe1d2"
METHODS=("original_audit_only","group_audit_only","audit_aware_independent",
         "audit_aware_group_nominal","audit_aware_group_adaptive")
KEYS=((0,0),(0,1),(1,0),(1,1))
COST=np.tile(d.COST,21)

def fit_group(f,y,x,groups,tr,te):
    proxy,cov,scale,_=d.fit(f,y,x,groups,tr,te)
    residual=y-f
    err=np.empty((len(tr),2))
    for name in sorted(set(groups[tr])):
        b=groups[tr]==name
        a=tr[~b]
        err[b]=residual[tr[b]]-d.ridge(x[a],residual[a],x[tr[b]])
    means=np.stack([err[groups[tr]==g].mean(0) for g in sorted(set(groups[tr]))])
    within=np.mean(np.stack([err[groups[tr]==g].var(0,ddof=1) for g in sorted(set(groups[tr]))]),axis=0)
    between=np.maximum(means.var(0,ddof=1)-within/3,0.)
    # Fixed shrinkage for only 14 development genotypes per fold.
    rho=.5*np.clip(between/np.maximum(between+within,1e-12),0,.8)
    diag=cov[:,[0,1],[0,1]].ravel()
    V=np.diag(diag)
    for i in range(len(te)):
        for k in range(i):
            if groups[te[i]]==groups[te[k]]:
                for j in range(2):
                    a,b=2*i+j,2*k+j
                    V[a,b]=V[b,a]=rho[j]*np.sqrt(diag[a]*diag[b])
    return proxy,V,scale,rho,cov

def pools_for(strata):
    return [np.flatnonzero(strata==h)*2+j for h,j in KEYS]

def optimal_audit(V,known,pools,W,budget):
    """Minimise expected normalized design variance over integer allocations.

    For weighted residual covariance C, E[S_z^2] =
    (trace(C)-sum(C)/M)/(M-1), assuming zero mean prediction residual.
    This is a model-based planning surrogate, not the final variance estimate.
    DP returns exact optimum for this separable objective, not global
    optimality over all adaptive policies.
    """
    if budget<0:return None
    dp=np.full(budget+1,np.inf); dp[0]=0.
    paths=[None]*(budget+1); paths[0]=()
    for (h,j),full in zip(KEYS,pools):
        ix=full[~known[full]]; M=len(ix)
        c=int(d.COST[j])
        options=[0] if M==0 else list(range(min(2,M),M+1))
        if M>1:
            cov=V[np.ix_(ix,ix)]
            ww=W[:,ix]
            trace=np.sum(ww**2*np.diag(cov)[None,:])
            total=np.sum((ww@cov)*ww)
            A=M*M*max(0.,float((trace-total/M)/(M-1)))/len(W)
        else:A=0.
        nxt=np.full_like(dp,np.inf); pick=np.full(budget+1,-1,int)
        for n in options:
            cost=n*c
            if cost>budget:continue
            loss=A*(1/n-1/M) if M>1 else 0.
            vals=dp[:budget-cost+1]+loss
            pos=np.arange(cost,budget+1)
            better=vals<nxt[pos]
            nxt[pos[better]]=vals[better];pick[pos[better]]=n
        newpaths=[None]*(budget+1)
        for k in np.flatnonzero(pick>=0):
            n=int(pick[k]); newpaths[k]=paths[k-n*c]+(n,)
        dp,paths=nxt,newpaths
    finite=np.flatnonzero(np.isfinite(dp))
    if not len(finite):return None
    k=min(finite,key=lambda b:(dp[b],-b))
    return float(dp[k]),dict(zip(KEYS,paths[k])),int(k)

def after(V,i):
    v=V[i,i]
    if v>1e-15:
        col=V[:,i]
        q=V-np.outer(col,col)/v
    else:q=V.copy()
    q[i,:]=q[:,i]=0.
    q=(q+q.T)*.5
    return q

def acquire(proxy,V,groups,strata,wn,y,budget,method):
    """Only queried values used in adaptive decisions; truth belongs to simulator."""
    g=proxy.ravel().copy()
    p=np.full(g.shape,np.nan)
    known=np.zeros(g.shape,bool)
    pools=pools_for(strata)
    W=wn.reshape(len(wn),-1)
    remain=budget
    trace=[]
    if method=="audit_aware_independent":
        V=np.diag(np.diag(V))
    while True:
        stop=optimal_audit(V,known,pools,W,remain)
        if stop is None:raise AssertionError("infeasible protected audit")
        if method=="group_audit_only":break
        best=None
        for i in np.flatnonzero(~known):
            cost=int(COST[i])
            if cost>remain:continue
            mask=known.copy();mask[i]=True
            q=after(V,i)
            alt=optimal_audit(q,mask,pools,W,remain-cost)
            if alt is None:continue
            item=(alt[0],int(i))
            if best is None or item<best[0]:best=(item,q,mask,cost)
        # The all-audit option is always available. Never force spending on pilot.
        if best is None or best[0][0]>=stop[0]-1e-12:break
        (_,i),q,mask,cost=best
        observed=float(y.ravel()[i])
        innovation=observed-g[i]
        oldvar=V[i,i]
        if oldvar>1e-15:g+=V[:,i]/oldvar*innovation
        p[i]=observed;known=mask;remain-=cost
        V=q
        if method=="audit_aware_group_adaptive" and oldvar>1e-15:
            # Prespecified empirical innovation inflation for the same
            # measurement/genotype; candidate heuristic, no distribution guarantee.
            factor=float(np.clip((4+innovation**2/oldvar)/5,.5,2.))
            cells=np.flatnonzero((np.repeat(groups,2)==groups[i//2])&
                                 (np.arange(len(g))%2==i%2)&~known)
            mult=np.ones(len(g));mult[cells]=np.sqrt(factor)
            V=V*mult[:,None]*mult[None,:]
        g=np.clip(g,0,np.tile([1.,31.],len(groups)))
        g[known]=p[known]
        trace.append({"cell":int(i),"cost":cost})
    return g.reshape(-1,2),p.reshape(-1,2),stop[1],trace

def test_dp():
    # Independent equal-variance 2x3 groups, two targets; compare exact
    # enumeration using the original objective to the new DP.
    strata=np.repeat([0,1],3)
    w,wn=d.weights(strata,np.ones(2))
    cov=np.tile(np.eye(2),(6,1,1))
    V=np.eye(12)
    for budget in (12,15,18):
        a=d.audit_only(cov,strata,wn,budget)
        result=optimal_audit(V,np.zeros(12,bool),pools_for(strata),wn.reshape(4,12),budget)
        if not np.isclose(result[0],d.variance(cov,np.zeros((6,2),bool),strata,a,wn)):
            raise AssertionError("audit DP mismatch")
    return True

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser()
    ap.add_argument("--repeats",type=int,default=128)
    args=ap.parse_args()
    if args.repeats<32 or OUT.exists():raise ValueError("invalid repetitions or existing output")
    d.prev.checked(d.OUT,OLD)
    d.prev.checked(d.prev.ST/"ceva_development_failure_diagnosis_v0.1.json",DIAG)
    test_dp()
    f,y,x,groups=d.load()
    names=sorted(set(groups),key=lambda g:d.stable("ceva-fold-v01:"+g))
    records=[]
    for fold in range(3):
        held=names[fold*7:(fold+1)*7]
        te=np.flatnonzero(np.isin(groups,held));tr=np.flatnonzero(~np.isin(groups,held))
        proxy,V,scale,rho,cov=fit_group(f,y,x,groups,tr,te)
        strata=np.isin(groups[te],held[3:]).astype(int)
        w,wn=d.weights(strata,scale)
        truth=np.einsum("kij,ij->k",w,y[te])
        s=np.tile(scale,2)
        for budget in d.BUDGETS:
            priorities=np.random.default_rng(20261129+100*fold+budget).random((args.repeats,len(te)*2))
            for method in METHODS:
                if method=="original_audit_only":
                    g=proxy;p=np.full_like(g,np.nan)
                    a=d.audit_only(cov,strata,wn,budget);trace=[]
                else:
                    # All these pilots are deterministic conditional on the
                    # exposed cohort. No need to repeat acquisition for audit seeds.
                    g,p,a,trace=acquire(proxy,V.copy(),groups[te],strata,wn,y[te],budget,method)
                pools=core.plan(p,strata,a)
                errors=[];costs=[]
                for pr in priorities:
                    ix=np.concatenate([cells[np.argsort(pr[cells],kind="stable")[:n]] for cells,n in pools]).astype(int)
                    cost=int(np.sum(np.isfinite(p)*d.COST)+sum(d.COST[ix%2]))
                    if cost>budget:raise AssertionError("budget exceeded")
                    out=core.estimate(g,p,strata,a,w,ix,y[te].ravel()[ix],np.zeros_like(g),np.broadcast_to([1.,31.],g.shape))
                    errors.append((out["point"]-truth).tolist());costs.append(cost)
                errors=np.asarray(errors)
                r={"fold":fold,"budget":budget,"method":method,"held_genotypes":held,
                   "group_rho":rho.tolist(),"mean_cost":float(np.mean(costs)),
                   "pilot_cost":int(sum(t["cost"] for t in trace)),"pilot":trace,
                   "audit":{str(k):v for k,v in a.items()},"normalized_mse":float(np.mean((errors/s)**2)),
                   "rmse_by_target":np.sqrt(np.mean(errors**2,axis=0)).tolist(),
                   "paired_errors":errors.tolist()}
                records.append(r)
                print(json.dumps({k:v for k,v in r.items() if k!="paired_errors"}),flush=True)
    summary=[]
    for budget in d.BUDGETS:
        for method in METHODS:
            rs=[r for r in records if r["budget"]==budget and r["method"]==method]
            summary.append({"budget":budget,"method":method,
              "equal_fold_normalized_rmse":float(np.sqrt(np.mean([r["normalized_mse"] for r in rs]))),
              "mean_cost":float(np.mean([r["mean_cost"] for r in rs])),
              "mean_pilot_cost":float(np.mean([r["pilot_cost"] for r in rs]))})
    report={"scope":"ONE_BOUNDED_POST_HOC_DEVELOPMENT_FOLLOWUP_NOT_CONFIRMATORY",
            "script_sha256":d.prev.sha(Path(__file__)),"source_report_sha256":OLD,
            "diagnosis_sha256":DIAG,"repeats":args.repeats,"dp_check":True,
            "summary":summary,"records":records,"gpu_calls":0,"provider_calls":0,
            "limitations":["Previously exposed 63 plants; no independent replication.",
             "All costs hypothetical and budgets ceilings; compare realized costs.",
             "Within-genotype Gaussian covariance and innovation inflation are conventional planning heuristics, not established novelty.",
             "Point-estimation feasibility only; no claim verdict or confidence-coverage claim.",
             "No full CEVA rollout, no faithful published active-inference reproduction. No held-out references accessed."]}
    with OUT.open("x") as f:json.dump(report,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(summary,indent=2))
    print("CEVA_ADAPTIVE_TRANSFER_SHA256="+d.prev.sha(OUT))
    print("CEVA_ADAPTIVE_TRANSFER_COMPLETE=true")
if __name__=="__main__":main()
