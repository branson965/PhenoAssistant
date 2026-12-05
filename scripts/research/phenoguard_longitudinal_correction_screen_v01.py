"""Post-hoc development feasibility for a distinct longitudinal hypothesis.

Not CEVA acquisition v0.3. No new predictions, test references, GPU or API.
All 63 previously exposed Arabidopsis plants, three frames each. Compare
joint contrast loss with strong simple calibration using the same trajectory
information. This is a conventional regression screen, not a novel method.
"""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from scripts.research import ceva_development_allocation_v01 as d
from scripts.research import phase8_saved_prediction_credibility as prev
OUT=prev.ST/"phenoguard_longitudinal_correction_screen_v0.1.json"
OLD="5c400502d2966105e127cdc0622c32ed82997be99c485d44fac93b266334a087"
PAIRS=((0,1),(1,2),(0,2))
NAMES=("early_middle","middle_late","early_late")
D=np.array([[-1.,1.,0.],[0.,-1.,1.],[-1.,0.,1.]])
METHODS=("raw","frame_ridge","sequence_level_ridge","direct_change_ridge","joint_level_change_ridge")
def load():
    prev.checked(prev.ST/"ceva_adaptive_transfer_v0.2.json",OLD)
    rows=[r for r in prev.gather() if r["cohort"]=="arabidopsis" and r["applicable"]]
    m=prev.checked(prev.ST/prev.SOURCES[2][1]/"manifest.json",prev.SOURCES[2][4])
    dims={c["case"]:np.prod(c["dimensions"]) for c in m["cases"]}
    plants={}
    for r in rows:
        k=(r["genotype"],r["replicate"]); b=r["time_bin"]
        if b in plants.setdefault(k,{}): raise ValueError("duplicate frame")
        plants[k][b]=r
    if len(rows)!=189 or len(plants)!=63: raise ValueError("development inventory drift")
    f=[]; y=[]; x=[]; groups=[]
    for k,p in sorted(plants.items()):
        if set(p)!={"early","middle","late"}: raise ValueError("incomplete trajectory")
        fi=[]; yi=[]; xi=[]
        for b in ("early","middle","late"):
            r=p[b]; v=r["metrics"]
            if not v or not v["structurally_accepted"]: raise ValueError("missing metrics")
            fi.append([r["foreground_fraction"],v["predicted_instances"]])
            yi.append([v["reference_union_area_px"]/dims[r["case"]],v["reference_instances"]])
            xi.append([r["score_mean"],r["score_min"],r["foreground_fraction"],r["overlap_fraction"],v["predicted_instances"]])
        f.append(fi);y.append(yi);x.append(xi);groups.append(k[0])
    f,y,x=map(lambda a:np.asarray(a,float),(f,y,x))
    if not all(np.isfinite(a).all() for a in (f,y,x)) or np.any(y<0) or np.any(y>np.array([1.,31.])):
        raise ValueError("nonfinite/out-of-domain input")
    if len(set(groups))!=21 or any(groups.count(g)!=3 for g in set(groups)): raise ValueError("group drift")
    return f,y,x,np.array(groups)
def differences(a): return np.einsum("kt,ntm->nkm",D,a)
def clip(a):return np.clip(a,0,[1.,31.])
def design(x,train):
    # Standardize observable trajectory features using training plants only.
    z=x.reshape(len(x),-1)
    z=(z-z[train].mean(0))/np.maximum(z[train].std(0),1e-8)
    z=np.column_stack((np.ones(len(z)),z))
    # Same feature map and parameter count for the two sequence-level models.
    A=np.einsum("tk,np->ntkp",np.eye(3),z).reshape(len(x),3,-1)
    return z,A
def sequence_fit(A,residual,tr,contrast_weight):
    # Each plant contributes three level and three contrast terms.
    X=A[tr].reshape(-1,A.shape[-1]);Y=residual[tr].reshape(-1,2)
    if contrast_weight:
        DX=np.einsum("kt,ntp->nkp",D,A[tr]).reshape(-1,A.shape[-1])
        DY=differences(residual[tr]).reshape(-1,2)
        X=np.vstack((X,np.sqrt(contrast_weight)*DX))
        Y=np.vstack((Y,np.sqrt(contrast_weight)*DY))
    reg=np.eye(X.shape[-1])
    # Do not penalize per-time intercepts.
    reg[np.arange(3)*(A.shape[-1]//3),np.arange(3)*(A.shape[-1]//3)]=0
    beta=np.linalg.solve(X.T@X+reg,X.T@Y)
    return np.einsum("ntp,pm->ntm",A,beta)
def test():
    rng=np.random.default_rng(1)
    x=rng.normal(size=(12,3,5)); r=rng.normal(size=(12,3,2))
    z,A=design(x,np.arange(8))
    p=sequence_fit(A,r,np.arange(8),1.)
    delta=differences(p)
    if not np.allclose(delta[:,0]+delta[:,1],delta[:,2]): raise AssertionError("contrast coherence")
    # No target-fold residual should influence a fitted prediction.
    r2=r.copy();r2[8:]+=100
    if not np.array_equal(p,sequence_fit(A,r2,np.arange(8),1.)): raise AssertionError("target leakage")
    return True
def main():
    os.umask(0o077)
    if OUT.exists():raise FileExistsError(OUT)
    test()
    f,y,x,groups=load()
    names=sorted(set(groups),key=lambda g:d.stable("ceva-fold-v01:"+g))
    records=[]
    for fold in range(3):
        held=names[fold*7:(fold+1)*7]
        te=np.flatnonzero(np.isin(groups,held));tr=np.flatnonzero(~np.isin(groups,held))
        if len(te)!=21 or len(tr)!=42:raise ValueError("fold drift")
        r=y-f
        z,A=design(x,tr)
        t=np.broadcast_to(np.eye(3)[None,:,:],(len(x),3,3))
        xf=np.concatenate((x,t),axis=2)
        frame=d.ridge(xf[tr].reshape(-1,8),r[tr].reshape(-1,2),xf[te].reshape(-1,8)).reshape(-1,3,2)
        level={"raw":f[te],"frame_ridge":clip(f[te]+frame),
            "sequence_level_ridge":clip(f[te]+sequence_fit(A,r,tr,0.)[te]),
            "joint_level_change_ridge":clip(f[te]+sequence_fit(A,r,tr,1.)[te])}
        # Direct per-contrast regression receives the entire same trajectory.
        # Fit each contrast separately with the same fixed ridge penalty.
        dr=differences(r)
        direct=np.stack([d.ridge(z[tr,1:],dr[tr,k],z[te,1:]) for k in range(3)],axis=1)
        changes={k:differences(v) for k,v in level.items()}
        changes["direct_change_ridge"]=np.clip(differences(f[te])+direct,[-1.,-31.],[1.,31.])
        truth=differences(y[te])
        # Common scale from TRAINING early-late references, not test outcomes.
        scale=np.maximum(differences(y[tr])[:,2,:].std(0),[.01,1.])
        for method in METHODS:
            e=changes[method]-truth
            row={"fold":fold,"method":method,"held_genotypes":held,"plants":len(te),"train_scale":scale.tolist(),
                "change_mae":np.abs(e).mean(0).tolist(),"change_rmse":np.sqrt((e**2).mean(0)).tolist(),
                "early_late_normalized_mse":float(np.mean((e[:,2,:]/scale)**2)),
                "all_change_normalized_mse":float(np.mean((e/scale)**2)),
                "coherence_mae":np.abs(changes[method][:,0]+changes[method][:,1]-changes[method][:,2]).mean(0).tolist(),
                "endpoint_mae":np.abs(level[method]-y[te]).mean((0,1)).tolist() if method in level else None,
                "paired_errors":e.tolist()}
            records.append(row)
    summary=[]
    for method in METHODS:
        rr=[r for r in records if r["method"]==method]
        summary.append({"method":method,"early_late_normalized_rmse":float(np.sqrt(np.mean([r["early_late_normalized_mse"] for r in rr]))),
            "all_change_normalized_rmse":float(np.sqrt(np.mean([r["all_change_normalized_mse"] for r in rr]))),
            "change_mae":np.mean([r["change_mae"] for r in rr],0).tolist(),
            "endpoint_mae":np.mean([r["endpoint_mae"] for r in rr],0).tolist() if rr[0]["endpoint_mae"] is not None else None,
            "coherence_mae":np.mean([r["coherence_mae"] for r in rr],0).tolist()})
    report={"scope":"EXPOSED_DEVELOPMENT_LONGITUDINAL_FEASIBILITY_NOT_NOVELTY_OR_CONFIRMATION",
        "script_sha256":prev.sha(Path(__file__)),"source_report_sha256":prev.SOURCES[2][3],
        "ceva_v02_receipt_sha256":OLD,"unit":"plant","targets":["projected_pixel_fraction","visible_instance_count"],
        "pairs":list(NAMES),"test_checks_pass":True,"summary":summary,"records":records,
        "limitations":["Previously exposed outcomes; no independent confirmation.",
        "Three sequence quantiles, not standardized biological ages; retrospective full trajectory available, not causal online forecasting.",
        "Ridge and joint contrast loss are conventional techniques; positive feasibility does not establish novelty.",
        "Count corrections are continuous estimates, not integer individual leaf enumerations.",
        "No new model inference, target cohort labels, interval claims or agent calls."],"gpu_calls":0,"provider_calls":0}
    with OUT.open("x") as h:json.dump(report,h,indent=2,allow_nan=False);h.write("\n")
    print(json.dumps(summary,indent=2))
    print("LONGITUDINAL_SCREEN_SHA256="+prev.sha(OUT))
    print("LONGITUDINAL_SCREEN_COMPLETE=true")
if __name__=="__main__":main()
