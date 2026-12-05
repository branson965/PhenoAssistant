"""CEVA development-only statistical core, not an approved evaluation protocol.

No held-out files, scientific model execution, provider calls, or GPU use.
Fixed pilot history, independent SRS without replacement per measurement
and stratum. All weights are fixed before audit. The correction is a
standard survey difference estimator, not a novelty claim.
"""
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/_staging/ceva_statistical_core_synthetic_v0.1.json"

def plan(pilot, strata, allocation):
    """Return remaining flat cell pools and fixed audit sizes; no truth input."""
    pilot = np.asarray(pilot, float)
    strata = np.asarray(strata)
    if pilot.ndim != 2 or len(strata) != len(pilot) or np.isinf(pilot).any():
        raise ValueError("invalid pilot/strata")
    pools = []
    ids = np.unique(strata)
    if set(allocation) != {(h.item() if hasattr(h, "item") else h, j) for h in ids for j in range(pilot.shape[1])}:
        raise ValueError("allocation must name every stratum and measurement")
    for h in ids:
        for j in range(pilot.shape[1]):
            ix = np.flatnonzero((strata == h) & np.isnan(pilot[:, j]))
            cells = ix * pilot.shape[1] + j
            n = allocation[h, j]
            if not isinstance(n, (int, np.integer)) or isinstance(n, (bool, np.bool_)):
                raise ValueError("audit size must be integer")
            if len(cells) == 0:
                if n != 0: raise ValueError("empty pool must have zero audit size")
                continue
            if not 1 <= n <= len(cells) or (n == 1 and len(cells) > 1):
                raise ValueError("noncensus pool needs >=2 draws for variance")
            pools.append((cells, int(n)))
    return pools

def draw(pools, rng):
    return np.concatenate([rng.choice(ix, n, replace=False) for ix,n in pools]).astype(int) if pools else np.empty(0,int)

def estimate(proxy, pilot, strata, allocation, weights, audit_indices,
             audit_values, lower, upper, alpha=.05):
    """Point/covariance and simultaneous bounded-outcome intervals.

    Conditional on pilot, fixed proxy, fixed coefficients, fixed allocation.
    Caller must actually use independent SRS per pool and not adapt to audit.
    Bounds must be valid by design (not estimated using test references).
    Normal intervals are marginal approximations, not coverage guarantees.
    Hoeffding bound uses independent pool draws, the without-replacement
    mgf domination by with-replacement sampling, and union bound over claims.
    """
    g,p,lo,hi = [np.asarray(v,float) for v in (proxy,pilot,lower,upper)]
    w = np.asarray(weights,float)
    if g.ndim != 2 or any(v.shape != g.shape for v in (p,lo,hi)) or w.ndim != 3 or w.shape[1:] != g.shape or not len(w):
        raise ValueError("shape mismatch")
    if not 0 < alpha < 1 or not all(np.isfinite(v).all() for v in (g,lo,hi,w)) or np.isinf(p).any() or np.any(lo>hi):
        raise ValueError("invalid numerical input")
    known = ~np.isnan(p)
    if np.any((p[known]<lo[known]) | (p[known]>hi[known])):
        raise ValueError("pilot outside declared outcome bounds")
    pools = plan(p,strata,allocation)
    ix = np.asarray(audit_indices)
    v = np.asarray(audit_values,float)
    if ix.ndim != 1 or ix.dtype.kind not in "iu" or v.shape != ix.shape or len(ix)!=len(set(ix.tolist())) or not np.isfinite(v).all():
        raise ValueError("invalid audit records")
    if np.any(ix<0) or np.any(ix>=g.size) or np.any(known.ravel()[ix]):
        raise ValueError("invalid or previously acquired audit cell")
    if np.any(v<lo.ravel()[ix]) or np.any(v>hi.ravel()[ix]):
        raise ValueError("audit outside declared outcome bounds")
    if len(ix)!=sum(n for _,n in pools):
        raise ValueError("audit size mismatch")
    audit = dict(zip(ix.tolist(),v.tolist()))
    g,p,lo,hi = [v.ravel() for v in (g,p,lo,hi)]
    W = w.reshape(len(w),-1)
    theta = W @ np.where(np.isnan(p),g,p)
    cov = np.zeros((len(w),len(w)))
    concentration = np.zeros(len(w))
    for cells,n in pools:
        sample = np.asarray([i for i in cells if i in audit],int)
        M = len(cells)
        if len(sample)!=n: raise ValueError("stratum audit count mismatch")
        residual = np.asarray([audit[i] for i in sample])-g[sample]
        z = W[:,sample]*residual[None,:]
        theta += M*z.mean(axis=1)
        if n==M: continue
        centered=z-z.mean(axis=1,keepdims=True)
        cov += M*M*(1-n/M)/n*(centered@centered.T)/(n-1)
        # Known bounds on every weighted residual, even when weights vary.
        l = W[:,cells]*(lo[cells]-g[cells])
        u = W[:,cells]*(hi[cells]-g[cells])
        width = np.maximum(l,u).max(axis=1)-np.minimum(l,u).min(axis=1)
        concentration += M*M*width*width/n
    # For K claims, P(any error exceeds radius) <= alpha by union bound.
    radius = np.sqrt(.5*concentration*np.log(2*len(w)/alpha))
    # Intersect with the known finite-population parameter range, incorporating
    # acquired truth. This does not reduce coverage when bounds are correct.
    obs = p.copy()
    obs[ix]=v
    remaining = np.isnan(obs)
    l = np.where(remaining,lo,obs)
    u = np.where(remaining,hi,obs)
    min_theta = np.minimum(W*l,W*u).sum(axis=1)
    max_theta = np.maximum(W*l,W*u).sum(axis=1)
    bound_lo=np.maximum(theta-radius,min_theta)
    bound_hi=np.minimum(theta+radius,max_theta)
    # An empty intersection represents a rare bound failure, not certainty.
    empty=bound_lo>bound_hi
    bound_lo[empty]=min_theta[empty]
    bound_hi[empty]=max_theta[empty]
    normal_radius=1.959963984540054*np.sqrt(np.maximum(0,np.diag(cov)))
    return {"point":theta,"covariance":cov,
            "bounded_lo":bound_lo,"bounded_hi":bound_hi,
            "normal95_lo":theta-normal_radius,"normal95_hi":theta+normal_radius}

def synthetic_exact():
    y=np.array([[.12,3],[.24,5],[.32,7],[.40,8],[.50,8],[.62,10],[.71,13],[.80,14]])
    g=y+np.array([[.05,1],[-.04,0],[.02,-2],[.01,1],[.08,-1],[-.06,2],[.03,0],[-.08,-2]])
    strata=np.repeat([0,1],4)
    p=np.full_like(y,np.nan)
    p[0,1]=y[0,1]
    j=1 if y[0,1]-g[0,1]<0 else 2
    p[j,0]=y[j,0]
    g[:,0]+=0.02*(p[0,1]-g[0,1])
    g[:,1]+=0.5*(p[0,1]-g[0,1])
    w=np.zeros((3,8,2))
    w[0,:,0]=np.repeat([-.25,.25],4)
    w[1,:,1]=np.repeat([-.25,.25],4)
    w[2,:,0]=.125
    w[2,:,1]=.0125
    lo=np.zeros_like(y); hi=np.broadcast_to([1.,31.],y.shape)
    allocation={(h,t):2 for h in (0,1) for t in (0,1)}
    pools=plan(p,strata,allocation)
    truth=np.einsum("kij,ij->k",w,y)
    points=[]; covs=[]; bounded=[]
    for picks in itertools.product(*(list(itertools.combinations(ix,n)) for ix,n in pools)):
        ix=np.array([i for a in picks for i in a],int)
        r=estimate(g,p,strata,allocation,w,ix,y.ravel()[ix],lo,hi)
        points.append(r["point"]); covs.append(r["covariance"])
        bounded.append((r["bounded_lo"]<=truth+1e-12)&(r["bounded_hi"]>=truth-1e-12))
    pts=np.asarray(points)
    empirical=np.cov(pts,rowvar=False,bias=True)
    estimated=np.mean(covs,axis=0)
    bias=pts.mean(axis=0)-truth
    if not np.allclose(bias,0,atol=1e-12) or not np.allclose(empirical,estimated,atol=1e-12):
        raise AssertionError("exact expectation or covariance identity failed")
    return {"combinations":len(pts),"truth":truth.tolist(),"mean":pts.mean(axis=0).tolist(),
            "max_abs_bias":float(np.max(np.abs(bias))),
            "max_abs_covariance_error":float(np.max(np.abs(empirical-estimated))),
            "simultaneous_bounded_coverage":float(np.all(bounded,axis=1).mean())}

def stress(repeats,seed):
    rng=np.random.default_rng(seed)
    N=60
    strata=np.repeat([0,1],N//2)
    w=np.zeros((3,N,2))
    w[0,:,0]=np.repeat([-2/N,2/N],N//2)
    w[1,:,1]=np.repeat([-2/N,2/N],N//2)
    w[2,:,0]=1/N
    lo=np.zeros((N,2)); hi=np.broadcast_to([1.,31.],lo.shape)
    records=[]
    for mode in ("ordinary","group_bias","rare_outlier"):
        for n in (3,8,16):
            errors=[]; normals=[]; bounds=[]; widths=[]; costs=[]
            for _ in range(repeats):
                x=rng.random(N)
                y=np.column_stack((np.clip(.15+.55*x+.10*strata,0,1),np.rint(3+16*x+2*strata)))
                e=rng.normal(size=(N,2))*[.05,1.]
                if mode=="group_bias": e+=strata[:,None]*[.18,-3.]
                if mode=="rare_outlier": e+= (rng.random(N)<.07)[:,None]*[.65,-12.]
                g=np.clip(y+e,lo,hi)
                # Deliberately adaptive development-only pilot: reveal one count
                # per group, use count residual to select a different area cell.
                p=np.full_like(y,np.nan)
                for h in (0,1):
                    ids=np.flatnonzero(strata==h)
                    j=int(rng.choice(ids)); p[j,1]=y[j,1]
                    residual=p[j,1]-g[j,1]
                    k=int(ids[np.argmax(g[ids,0])] if residual>0 else ids[np.argmin(g[ids,0])])
                    p[k,0]=y[k,0]
                    g[ids,0]=np.clip(g[ids,0]+.01*residual,0,1)
                    g[ids,1]=np.clip(g[ids,1]+residual,0,31)
                allocation={(h,t):n for h in (0,1) for t in (0,1)}
                ix=draw(plan(p,strata,allocation),rng)
                r=estimate(g,p,strata,allocation,w,ix,y.ravel()[ix],lo,hi)
                truth=np.einsum("kij,ij->k",w,y)
                errors.append(r["point"]-truth)
                normals.append((r["normal95_lo"]<=truth)&(r["normal95_hi"]>=truth))
                bounds.append((r["bounded_lo"]<=truth)&(r["bounded_hi"]>=truth))
                widths.append(r["bounded_hi"]-r["bounded_lo"])
                costs.append(int(np.isfinite(p).sum()+len(ix)))
            err=np.asarray(errors)
            records.append({"scenario":mode,"audit_per_pool":n,"repeats":repeats,
                 "equal_unit_cost":costs[0],"bias":err.mean(axis=0).tolist(),
                 "rmse":np.sqrt((err**2).mean(axis=0)).tolist(),
                 "normal95_marginal_coverage":np.mean(normals,axis=0).tolist(),
                 "bounded_simultaneous_coverage":float(np.all(bounds,axis=1).mean()),
                 "mean_bounded_width":np.mean(widths,axis=0).tolist()})
    return records

def fail_closed():
    p=np.full((4,2),np.nan)
    s=np.array([0,0,1,1])
    try: plan(p,s,{(h,t):1 for h in (0,1) for t in (0,1)})
    except ValueError: pass
    else: raise AssertionError("noncensus single draw accepted")
    g=np.zeros_like(p); w=np.ones((1,4,2)); lo=g; hi=np.ones_like(g)
    a={(h,t):2 for h in (0,1) for t in (0,1)}
    ix=draw(plan(p,s,a),np.random.default_rng(3))
    r=estimate(g,p,s,a,w,ix,np.ones(8),lo,hi)
    if not np.allclose(r["point"],8) or not np.allclose(r["covariance"],0) or not np.allclose(r["bounded_lo"],8) or not np.allclose(r["bounded_hi"],8):
        raise AssertionError("census failed")
    try: estimate(g,p,s,a,w,np.repeat(ix[0],8),np.ones(8),lo,hi)
    except ValueError: pass
    else: raise AssertionError("duplicate sample accepted")
    try: estimate(g,p,s,a,w,ix,np.full(8,2.),lo,hi)
    except ValueError: pass
    else: raise AssertionError("out-of-bounds truth accepted")
    return {"census":True,"single_draw_rejected":True,"duplicate_rejected":True,"bounds_violation_rejected":True}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repeats",type=int,default=1000)
    p.add_argument("--seed",type=int,default=20261129)
    args=p.parse_args()
    if args.repeats<100: raise ValueError("at least 100 repeats")
    if OUT.exists(): raise FileExistsError(OUT)
    report={"scope":"SYNTHETIC_DEVELOPMENT_ONLY_NOT_POLICY_EFFICACY",
        "script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "seed":args.seed,"exact":synthetic_exact(),"fail_closed":fail_closed(),
        "stress":stress(args.repeats,args.seed),
        "limitations":["Fixed finite population estimands; known synthetic bounds only.",
            "Normal intervals are marginal approximations; bounded intervals conservative.",
            "Equal unit costs only; no CEVA acquisition or baseline superiority tested.",
            "Conditional independence of audit draws assumed; no optional stopping.",
            "No reference data or held-out specimens accessed."],
        "gpu_calls":0,"provider_calls":0}
    with OUT.open("x") as f: json.dump(report,f,indent=2,allow_nan=False); f.write("\n")
    print(json.dumps(report,indent=2,allow_nan=False))
    print("CEVA_STATISTICAL_CORE_SHA256="+hashlib.sha256(OUT.read_bytes()).hexdigest())
    print("CEVA_SYNTHETIC_IDENTITY_CHECK_PASS=true")

if __name__=="__main__": main()
