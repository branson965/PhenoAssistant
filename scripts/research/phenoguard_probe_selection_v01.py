"""Post-hoc development-only matched-pass probe selection from frozen cache.

One measurement query per specimen. Every action includes identity and exactly
k-1 probes. Selection uses only identity features, not unselected responses.
Nested grouped training; no GPU, provider, new data, or held-out cohort access.
Not a sequential policy or novelty/confirmatory experiment.
"""
from __future__ import annotations
import itertools
import json
import os
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_measurement_probe_v01 as p
from scripts.research import ceva_development_allocation_v01 as d
OUT=p.OUT/"selection_v0.1.json"
SCORE="b8ac695c2417198bd61186e673b981cef6692d81db980aa3f7aad0d70c84ca9b"
BUDGETS=(1,2,3,5)
LIMITS=np.array([1.,31.])

def load():
    s=p.prev.checked(p.OUT/"score.json",SCORE)
    if s["status"]!="DEVELOPMENT_SCREEN_COMPLETE" or s["registered"]!=315 or s["failed"] or s["identity_drift_cases"]:raise ValueError("invalid probe receipt")
    if s["script_sha256"]!=p.prev.sha(Path(p.__file__)):raise ValueError("original script drift")
    m,cases=p.inputs()
    data={}
    for j in range(p.SHARDS):
        h=p.prev.checked(p.OUT/f"shard_{j:02d}.json",s["shard_sha256"][j])
        for r in h["rows"]:
            key=(r["case"],r["probe"])
            if key in data or r["state"]!="SUCCEEDED":raise ValueError("invalid cache")
            data[key]=r
    if len(data)!=315:raise ValueError("cache inventory")
    old={r["case"]:r for r in p.prev.gather() if r["cohort"]=="arabidopsis" and r["applicable"] and r["time_bin"]=="middle"}
    x=[];z=[];g=[];y=[];groups=[];ids=[]
    for c in cases:
        r=old[c["case"]];v=r["metrics"]
        a=[data[c["case"],q] for q in p.PROBES]
        if any(t["image_sha256"]!=c["sha256"] for t in a):raise ValueError("image drift")
        if a[0]["area_px"]!=v["projected_union_area_px"] or a[0]["count"]!=v["predicted_instances"]:raise ValueError("identity drift")
        x.append([r["score_mean"],r["score_min"],r["foreground_fraction"],r["overlap_fraction"],v["predicted_instances"]])
        z.append([[t["area_fraction"],t["count"]] for t in a])
        g.append([1-t["anchor_union_iou"] for t in a])
        y.append([v["reference_union_area_px"]/np.prod(c["dimensions"]),v["reference_instances"]])
        groups.append(c["genotype"]);ids.append(c["case"])
    x,z,g,y=map(lambda q:np.asarray(q,float),(x,z,g,y))
    if not all(np.isfinite(q).all() for q in (x,z,g,y)) or np.any(y<0) or np.any(y>LIMITS):raise ValueError("invalid measurements")
    return x,z,g,y,np.array(groups),ids

def actions(k):
    return [( (0,)+ss, agg) for ss in itertools.combinations(range(1,5),k-1)
            for agg in (("mean","ridge") if k==1 else ("mean","median","ridge"))]

def predict(x,z,g,y,tr,te,menu):
    # Offline predictions for each possible action. A deployed action would
    # evaluate only its selected probes. No unselected responses enter selector.
    out=[]
    for ss,agg in menu:
        if agg=="mean":pred=z[te][:,ss,:].mean(1)
        elif agg=="median":pred=np.median(z[te][:,ss,:],axis=1)
        else:
            a=np.array(ss[1:],int)
            extra=(z[:,a,:]-z[:,0:1,:]).reshape(len(z),-1)
            features=np.column_stack((x,g[:,a],extra))
            pred=z[te,0]+d.ridge(features[tr],y[tr]-z[tr,0],features[te])
        out.append(np.clip(pred,0,LIMITS))
    return np.stack(out,axis=1)

def fit_select(x,z,g,y,groups,tr,te,menu):
    # Inner leave-genotype-out predictions for candidate selection and
    # learned risk targets. All scales use the corresponding training split.
    losses=np.full((len(tr),len(menu),2),np.nan)
    for h in sorted(set(groups[tr])):
        b=groups[tr]==h; a=tr[~b]; v=tr[b]
        pred=predict(x,z,g,y,a,v,menu)
        scale=np.maximum(y[a].std(0),[.01,1.])
        losses[b]=((pred-y[v,None,:])/scale)**2
    if not np.isfinite(losses).all():raise ValueError("inner fold incomplete")
    avg=losses.mean(0)
    fixed_shared=int(np.argmin(avg.mean(1)))
    fixed_task=np.argmin(avg,axis=0)
    # Fixed ridge penalty, same input features and risk predictions for
    # shared vs measurement-conditioned selectors.
    risk=d.ridge(x[tr],losses.reshape(len(tr),-1),x[te]).reshape(len(te),len(menu),2)
    risk=np.maximum(risk,0)
    return {"fixed_shared":np.full((len(te),2),fixed_shared,int),
            "fixed_task":np.tile(fixed_task,(len(te),1)),
            "learned_shared":np.repeat(np.argmin(risk.mean(2),axis=1)[:,None],2,axis=1),
            "learned_task":np.argmin(risk,axis=1)}

def test():
    # Selector must be invariant to all outer-target labels and unavailable
    # transformed responses. This tests the actual selection routine.
    rng=np.random.default_rng(7)
    x=rng.normal(size=(18,5));z=rng.uniform(0,1,(18,5,2));g=rng.random((18,5));y=rng.random((18,2))
    groups=np.repeat(np.arange(6),3);tr=np.arange(12);te=np.arange(12,18)
    menu=actions(3)
    a=fit_select(x,z,g,y,groups,tr,te,menu)
    zz=z.copy();gg=g.copy();yy=y.copy()
    zz[te,1:]+=100;gg[te,1:]+=100;yy[te]+=100
    b=fit_select(x,zz,gg,yy,groups,tr,te,menu)
    if not all(np.array_equal(a[k],b[k]) for k in a):raise AssertionError("selector leakage")
    if len(menu)!=18 or any(len(ss)!=3 or ss[0]!=0 for ss,_ in menu):raise AssertionError("pass budget")
    return True

def main():
    os.umask(0o077)
    if OUT.exists():raise FileExistsError(OUT)
    test()
    x,z,g,y,groups,ids=load()
    names=sorted(set(groups),key=lambda q:d.stable("ceva-fold-v01:"+q))
    records=[]
    for fold in range(3):
        held=names[fold*7:(fold+1)*7]
        tr=np.flatnonzero(~np.isin(groups,held));te=np.flatnonzero(np.isin(groups,held))
        scale=np.maximum(y[tr].std(0),[.01,1.])
        for k in BUDGETS:
            menu=actions(k)
            sel=fit_select(x,z,g,y,groups,tr,te,menu)
            pred=predict(x,z,g,y,tr,te,menu)
            errors=pred-y[te,None,:]
            def record(method,e2,ae,selection=None):
                row={"fold":fold,"passes":k,"method":method,"plants":len(te),
                    "held_genotypes":held,"case_ids":[ids[i] for i in te],
                    "normalized_mse":float(np.mean(e2/scale**2)),
                    "normalized_mse_by_target":np.mean(e2/scale**2,axis=0).tolist(),
                    "mae":np.mean(ae,axis=0).tolist(),
                    "squared_errors":e2.tolist()}
                if selection is not None:
                    row["choices"]=[[{"probes":[p.PROBES[i] for i in menu[j][0]],"aggregator":menu[j][1]} for j in a] for a in selection]
                records.append(row)
            for method,a in sel.items():
                e=errors[np.arange(len(te))[:,None],a,np.arange(2)[None,:]]
                record(method,e**2,np.abs(e),a)
            # Exact expected risk of uniform subset, not an ensemble across
            # subsets (which would secretly spend the full five passes).
            for agg in ("mean","median","ridge"):
                ii=[j for j,(_,t) in enumerate(menu) if t==agg]
                if ii:
                    e=errors[:,ii,:]
                    record("uniform_subset_"+agg,(e**2).mean(1),np.abs(e).mean(1))
    summary=[]
    for k in BUDGETS:
        for method in sorted({r["method"] for r in records if r["passes"]==k}):
            rr=[r for r in records if r["passes"]==k and r["method"]==method]
            summary.append({"passes":k,"method":method,
                "normalized_rmse":float(np.sqrt(np.mean([r["normalized_mse"] for r in rr]))),
                "target_normalized_rmse":np.sqrt(np.mean([r["normalized_mse_by_target"] for r in rr],0)).tolist(),
                "mae":np.mean([r["mae"] for r in rr],0).tolist(),
                "fold_rmse":[float(np.sqrt(r["normalized_mse"])) for r in rr]})
    report={"scope":"POST_HOC_EXPOSED_DEVELOPMENT_ONLY","source_score_sha256":SCORE,
        "script_sha256":p.prev.sha(Path(__file__)),"primary_passes":3,"checks_pass":True,
        "summary":summary,"records":records,"gpu_calls":0,"provider_calls":0,
        "limitations":["One requested target per specimen; two separate queries may require union of selected subsets.",
          "Pass count, not measured latency or energy, is matched.",
          "Inner OOF candidate selection and loss regression trained only on outer training genotypes; prior exploration means no independent validation.",
          "Learned selection is one-shot after identity, not sequential; conventional supervised action selection, novelty not established.",
          "Primary budget three nominated post hoc after full-probe screen, before this comparison; two and five descriptive.",
          "No new predictions or candidate held-out specimens accessed."]}
    p.pilot.write(OUT,report)
    print(json.dumps(summary,indent=2))
    print("PROBE_SELECTION_SHA256="+p.prev.sha(OUT))
    print("PROBE_SELECTION_COMPLETE=true")
if __name__=="__main__":main()
