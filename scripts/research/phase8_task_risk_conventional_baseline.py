"""Exploratory grouped out-of-fold conventional task-risk baseline.

Not an independent test, not an agent trial, not a deployable calibrated risk
model. Known development cohorts only. No GPU, network or provider calls.
"""
from __future__ import annotations
import hashlib
import json
import os
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from scripts.research import phase8_saved_prediction_credibility as prev
OUT=prev.ST/"phase8_task_risk_conventional_baseline_v0.1.json"
TASK_SHA="e2015e2f72b76cdfe977aef5e54cf2cc890c4974486b2f5e8e0530f6194c55c1"
TASKS=("area","count")
FEATURES=("score_mean","score_min","foreground_fraction","overlap_fraction","predicted_instances")
# Fixed regularization and descriptive thresholds, no hyperparameter search.
RIDGE=1.0

def fit_predict(x,y,z):
    center=x.mean(axis=0)
    scale=x.std(axis=0)
    scale=np.where(scale>1e-12,scale,1.)
    u=(x-center)/scale
    v=(z-center)/scale
    intercept=y.mean(axis=0)
    w=np.linalg.solve(u.T@u+RIDGE*np.eye(u.shape[1]),u.T@(y-intercept))
    return v@w+intercept

def rowkey(r):
    return hashlib.sha256(("risk-baseline-v1:"+r["cohort"]+":"+str(r["case"])).encode()).hexdigest()

def evaluate(rows):
    x=np.asarray([[r["metrics"][k] if k=="predicted_instances" else r[k] for k in FEATURES] for r in rows],float)
    if not np.isfinite(x).all(): raise ValueError("missing/nonfinite observable feature")
    y=np.asarray([[r["metrics"]["projected_area_relative_error"]>.1,r["metrics"]["count_absolute_error"]>2] for r in rows],float)
    group=np.asarray([r["group"] for r in rows])
    keys=[rowkey(r) for r in rows]
    pred=np.full_like(y,np.nan)
    shared=np.full(len(rows),np.nan)
    folds=[]
    for g in sorted(set(group)):
        test=np.flatnonzero(group==g)
        train=np.flatnonzero(group!=g)
        if not len(test) or not len(train): raise ValueError("empty fold")
        pred[test]=fit_predict(x[train],y[train],x[test])
        shared[test]=fit_predict(x[train],y[train].mean(axis=1),x[test])
        folds.append({"held_out_group":str(g),"n_train":len(train),"n_test":len(test),"train_errors":y[train].sum(axis=0).astype(int).tolist(),"test_errors":y[test].sum(axis=0).astype(int).tolist()})
    if not np.isfinite(pred).all() or not np.isfinite(shared).all(): raise ValueError("incomplete out-of-fold scoring")
    methods={"task_specific_ridge":pred,"task_agnostic_ridge":np.repeat(shared[:,None],2,axis=1),
             "mean_score":np.repeat(-x[:,0,None],2,axis=1),"minimum_score":np.repeat(-x[:,1,None],2,axis=1)}
    results={}
    # Same exact number retained within each held-out group for every policy.
    # Retrospective ranking uses held-out observable scores only; no threshold
    # is selected by held-out outcomes. Fixed hash tie break.
    for f in (1.,.75,.5,.25):
        kept_by_method={m:[[],[]] for m in methods}
        expected=np.zeros(2)
        oracle=np.zeros(2)
        n_kept=0
        for g in sorted(set(group)):
            ix=np.flatnonzero(group==g)
            k=max(1,int(np.floor(f*len(ix))))
            n_kept+=k
            expected+=k*y[ix].mean(axis=0)
            oracle+=np.maximum(0,y[ix].sum(axis=0)-(len(ix)-k))
            for m,s in methods.items():
                for t in range(2):
                    ranked=sorted(ix,key=lambda j:(s[j,t],keys[j]))
                    kept_by_method[m][t].extend(ranked[:k])
        results[str(f)]={"actual_coverage":n_kept/len(rows),"reports_per_task":n_kept,
            "random_expected_error_rate":dict(zip(TASKS,(expected/n_kept).tolist())),
            "oracle_minimum_error_rate":dict(zip(TASKS,(oracle/n_kept).tolist())),
            "policies":{m:{task:{"errors":int(y[ix,t].sum()),"error_rate":float(y[ix,t].mean())}
                          for t,(task,ix) in enumerate(zip(TASKS,kept))}
                        for m,kept in kept_by_method.items()},
            "task_specific_different_reporting_sets":len(set(kept_by_method["task_specific_ridge"][0])^set(kept_by_method["task_specific_ridge"][1]))}
    return {"frames":len(rows),"groups":len(folds),"folds":folds,"curves":results,
            "total_errors":dict(zip(TASKS,y.sum(axis=0).astype(int).tolist()))}

def main():
    os.umask(0o077)
    if OUT.exists(): raise FileExistsError("preserve prior report")
    prev.checked(prev.ST/"phase8_task_conditioned_diagnostics_v0.1.json",TASK_SHA)
    rows=[r for r in prev.gather() if r["applicable"]]
    if len(rows)!=221 or any(r["state"]!="SUCCEEDED" or not r["metrics"]["structurally_accepted"] for r in rows): raise ValueError("input drift")
    tray={}
    for cohort,folder,_,_,manifest_sha,_,_ in prev.SOURCES[:2]:
        doc=prev.checked(prev.ST/folder/"manifest.json",manifest_sha)
        for c in doc["cases"]:
            tray[cohort,c["case"]]=str(c["case"] if cohort=="potato_pilot" else c["tray"])
    for r in rows:
        r["group"]=str(r["genotype"]) if r["cohort"]=="arabidopsis" else tray[r["cohort"],r["case"]]
    potato=[r for r in rows if r["cohort"]!="arabidopsis"]
    ara=[r for r in rows if r["cohort"]=="arabidopsis"]
    if len(potato)!=32 or len(ara)!=189 or len({r["group"] for r in potato})!=8 or len({r["group"] for r in ara})!=21: raise ValueError("group inventory drift")
    report={"scope":"EXPLORATORY_GROUPED_OUT_OF_FOLD_CONVENTIONAL_BASELINE_NOT_INDEPENDENT_VALIDATION",
            "task_diagnostics_sha256":TASK_SHA,"source_report_sha256":{x[0]:x[3] for x in prev.SOURCES},
            "script_sha256":prev.sha(Path(__file__)),"features":list(FEATURES),"ridge_penalty":RIDGE,
            "potato_leave_tray_out":evaluate(potato),"arabidopsis_leave_genotype_out":evaluate(ara),
            "limitations":["All outcomes already explored; not independent validation. Fixed diagnostic thresholds are not biologically adjudicated.",
              "Scores are linear rankings, not calibrated probabilities. Training standardization uses training folds only.",
              "Exact within-fold coverage uses batch ranking and deterministic hash tie breaks; not a single-case deployable threshold.",
              "Small cohorts, rare events, repeated plant frames, possible checkpoint training overlap. No agent effectiveness or causal species claims.",
              "Oracle uses reference outcomes only for descriptive upper bound. No test labels enter feature matrices or model fitting."],
            "gpu_calls":0,"provider_calls":0,"registered_agent_trials":0}
    with OUT.open("x") as f: json.dump(report,f,indent=2,allow_nan=False); f.write("\n")
    print(json.dumps(report,indent=2,allow_nan=False))
    print("CONVENTIONAL_TASK_RISK_SHA256="+prev.sha(OUT))
if __name__=="__main__": main()
