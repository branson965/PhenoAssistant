"""Bounded internal IJCAI evidence pack; AI-assisted research code.
No held-out pixels/labels, new inference, provider calls or protocol approval.
Exposures: metadata-only reconstruction. Comparators: existing 63-plant cache,
two pre-specified conventional controls, not an independent result or new method.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
ST = ROOT / "data/_staging"
OLD_SHA = "fa12875f135a96430dd4b4ad26d9216c687f8af2624fdc0537a88eec0eb71f94"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def checked(p, h):
    if sha(p) != h:
        raise ValueError("hash mismatch: " + str(p))
    return json.loads(p.read_text())

def receipt(p, obj):
    encoded = json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if p.exists():
        if json.loads(p.read_text()) != json.loads(encoded):
            raise ValueError("existing receipt differs: " + str(p))
    else:
        with p.open("x") as f:
            f.write(encoded)
    print("RECEIPT_SHA256=" + sha(p), flush=True)

def exposures():
    src = ST / "phenoleaf_ts_source_v0.1"
    dev = ST / "phenoleaf_ts_reciprocal_v0.1"
    prior = ST / "ceva_prospective_eligibility_candidate_v0.1.json"
    inv = checked(src/"inventory.json", "9f5acca765bf046461e702001ed3eae794027a471784fc6565a78660b36d0c92")
    m = checked(dev/"manifest.json", "b3461d3eb709987adac3e3126d6f5fc8970dcba50c3d0808bc02c45023fb4d93")
    checked(prior, "1fcba6d87a6363292376288744a1cd90cecc11a3839bb28e472424c029d8f46c")
    sel = checked(dev/"selection.json", m["selection_sha256"])
    raw, labels = {}, {}
    for row in inv["members"]:
        p = PurePosixPath(row["path"])
        if p.suffix.lower() != ".png":
            continue
        assert len(p.parts)==5 and p.parts[0]=="PhenoLeaf-TS_DS"
        assert p.parts[1] in ("01_raw_dataset","02_leaf_labels")
        key = (p.parts[2],p.parts[3],p.stem)
        target = raw if p.parts[1]=="01_raw_dataset" else labels
        assert key not in target
        target[key]=row
    assert len(raw)==len(labels)==17082
    groups={k[:2] for k in raw}
    development={(r["genotype"],r["replicate"]) for r in sel["selected"]}
    assert development=={(r["genotype"],r["replicate"]) for r in m["cases"]}
    keys=sorted(labels)
    mid=len(keys)//2
    inspected={k[:2] for k in keys[:3]+keys[mid:mid+3]}
    assert development<=groups and inspected<=groups
    excluded=development|inspected
    extra=inspected-development
    candidates=groups-excluded
    assert (len(groups),len(development),len(extra),len(excluded),len(candidates))==(318,63,2,65,253)
    fingerprints={(r["size"],r["crc32"]) for k,r in raw.items() if k[:2] in excluded}
    suspects={k[:2] for k,r in raw.items() if k[:2] in candidates and (r["size"],r["crc32"]) in fingerprints}
    assert not suspects
    obj={"schema":"phenoguard-exposure-exclusion-v0.1",
         "scope":"METADATA_ONLY_CANDIDATE_ELIGIBILITY",
         "source_inventory_sha256":sha(src/"inventory.json"),
         "development_manifest_sha256":sha(dev/"manifest.json"),
         "development_selection_sha256":sha(dev/"selection.json"),
         "previous_eligibility_sha256":sha(prior),
         "development_groups":sorted(development),"inspection_groups":sorted(inspected),
         "additional_inspection_groups":sorted(extra),"excluded_groups":sorted(excluded),
         "candidate_groups":sorted(candidates),"duplicate_suspect_groups":sorted(suspects),
         "independent_custodian_approved":False,"checkpoint_training_overlap_cleared":False,
         "test_split_assigned":False,"new_images_opened":False,"new_masks_opened":False,
         "gpu_calls":0,"provider_calls":0}
    receipt(ST/"phenoguard_exposure_exclusion_receipt_v0.1.json",obj)
    print("PLANTS=318 DEVELOPMENT=63 EXTRA=2 EXCLUDED=65 CANDIDATES=253 CRC_SUSPECTS=0")
    print("PHENOGUARD_EXPOSURE_EXCLUSION_RECEIPT_PASS=true")

def joint_choice(menu, risk):
    """Choose one common subset, then separately choose both aggregators.
    risk has shape (specimen, action, measurement); lower is better.
    Ties use original menu order, no new hyperparameters.
    """
    import numpy as np
    subsets=list(dict.fromkeys(ss for ss,_ in menu))
    picks=[]; scores=[]
    for ss in subsets:
        ii=np.array([j for j,(a,_) in enumerate(menu) if a==ss])
        r=risk[:,ii,:]
        best=np.argmin(r,axis=1)
        picks.append(ii[best])
        scores.append(np.min(r,axis=1).mean(1))
    scores=np.stack(scores,axis=1)
    picks=np.stack(picks,axis=1)
    return picks[np.arange(len(risk)),np.argmin(scores,axis=1),:]

def risk_model(s,x,z,g,y,groups,tr,te,menu):
    import numpy as np
    # Exact original inner OOF recipe, no held labels or unacquired probes.
    losses=np.full((len(tr),len(menu),2),np.nan)
    for h in sorted(set(groups[tr])):
        b=groups[tr]==h; a=tr[~b]; v=tr[b]
        pred=s.predict(x,z,g,y,a,v,menu)
        scale=np.maximum(y[a].std(0),[.01,1.])
        losses[b]=((pred-y[v,None,:])/scale)**2
    assert np.isfinite(losses).all()
    return np.maximum(s.d.ridge(x[tr],losses.reshape(len(tr),-1),x[te]).reshape(len(te),len(menu),2),0)

def test_joint():
    import numpy as np
    menu=[((0,1,2),"mean"),((0,1,2),"ridge"),((0,2,3),"mean"),((0,2,3),"ridge")]
    risk=np.array([[[0,9],[9,0],[2,2],[3,3]],[[5,5],[4,4],[1,3],[2,0]]],float)
    got=joint_choice(menu,risk)
    assert got.tolist()==[[0,1],[2,3]]
    assert joint_choice(menu,np.zeros_like(risk)).tolist()==[[0,0],[0,0]]

def comparators():
    import numpy as np
    from scripts.research import phenoguard_probe_selection_v01 as s
    old=checked(s.OUT,OLD_SHA)
    assert old["scope"]=="POST_HOC_EXPOSED_DEVELOPMENT_ONLY"
    assert old["gpu_calls"]==old["provider_calls"]==0
    assert old["script_sha256"]==sha(Path(s.__file__))
    s.test(); test_joint()
    x,z,g,y,groups,ids=s.load()
    assert len(x)==len(set(ids))==63 and len(set(groups))==21
    names=sorted(set(groups),key=lambda q:s.d.stable("ceva-fold-v01:"+q))
    records=[]
    def oldrow(f,k,m):
        rows=[r for r in old["records"] if (r["fold"],r["passes"],r["method"])==(f,k,m)]
        assert len(rows)==1
        return rows[0]
    def check_replay(f,k,m,te,scale,menu,pred,choices):
        r=oldrow(f,k,m)
        assert r["case_ids"]==[ids[i] for i in te]
        original=[[{"probes":[s.p.PROBES[i] for i in menu[j][0]],"aggregator":menu[j][1]} for j in a] for a in choices]
        assert original==r["choices"], ("choice replay",f,k,m)
        e=pred[np.arange(len(te))[:,None],choices,np.arange(2)[None,:]]-y[te]
        np.testing.assert_allclose(e**2,r["squared_errors"],rtol=1e-9,atol=1e-12)
        np.testing.assert_allclose(np.mean(e**2/scale**2,axis=0),r["normalized_mse_by_target"],rtol=1e-9,atol=1e-12)
        return e
    def add(f,name,te,scale,e,cost,choices):
        records.append({"fold":f,"method":name,"plants":len(te),"case_ids":[ids[i] for i in te],
                        "unique_passes":list(map(int,cost)),
                        "squared_errors":(e**2).tolist(),
                        "normalized_mse_by_target":np.mean(e**2/scale**2,axis=0).tolist(),
                        "mae":np.mean(np.abs(e),axis=0).tolist(),"choices":choices})
    for f in range(3):
        held=names[7*f:7*(f+1)]
        tr=np.flatnonzero(~np.isin(groups,held));te=np.flatnonzero(np.isin(groups,held))
        assert len(tr)==42 and len(te)==21
        scale=np.maximum(y[tr].std(0),[.01,1.])
        menu=s.actions(3)
        risk=risk_model(s,x,z,g,y,groups,tr,te,menu)
        baseline=s.fit_select(x,z,g,y,groups,tr,te,menu)
        shared=np.repeat(np.argmin(risk.mean(2),axis=1)[:,None],2,axis=1)
        independent=np.argmin(risk,axis=1)
        assert np.array_equal(shared,baseline["learned_shared"])
        assert np.array_equal(independent,baseline["learned_task"])
        choices=joint_choice(menu,risk)
        # Invariance test on actual outer fold, before computing new errors.
        zz=z.copy();gg=g.copy();yy=y.copy()
        zz[te,1:]+=100;gg[te,1:]+=100;yy[te]+=100
        altered=risk_model(s,x,zz,gg,yy,groups,tr,te,menu)
        np.testing.assert_array_equal(choices,joint_choice(menu,altered))
        pred=s.predict(x,z,g,y,tr,te,menu)
        for method,a in (("learned_shared_replay",shared),("learned_task_replay",independent)):
            e=check_replay(f,3,method.removesuffix("_replay"),te,scale,menu,pred,a)
            cost=[len(set(menu[i][0])|set(menu[j][0])) for i,j in a]
            add(f,method,te,scale,e,cost,a.tolist())
        e=pred[np.arange(len(te))[:,None],choices,np.arange(2)[None,:]]-y[te]
        assert all(menu[i][0]==menu[j][0] for i,j in choices)
        add(f,"shared_subset_separate_aggregation",te,scale,e,[3]*len(te),choices.tolist())
        # Hybrid: fixed 1-pass ridge area, exactly the existing 3-pass
        # learned count selector. Identity is shared, so total is 3 passes.
        m1=s.actions(1);p1=s.predict(x,z,g,y,tr,te,m1)
        idx=m1.index(((0,),"ridge"))
        area=p1[:,idx,0]-y[te,0]
        r=oldrow(f,1,"uniform_subset_ridge")
        assert r["case_ids"]==[ids[i] for i in te]
        np.testing.assert_allclose(area**2,np.asarray(r["squared_errors"])[:,0],rtol=1e-9,atol=1e-12)
        count=pred[np.arange(len(te)),independent[:,1],1]-y[te,1]
        add(f,"identity_ridge_area_learned_count",te,scale,np.column_stack((area,count)),[3]*len(te),
            [{"area":"identity_ridge","count_action_index":int(j)} for j in independent[:,1]])
    summary=[]
    for method in sorted({r["method"] for r in records}):
        rr=[r for r in records if r["method"]==method]
        mse=np.mean([r["normalized_mse_by_target"] for r in rr],axis=0)
        costs=[c for r in rr for c in r["unique_passes"]]
        assert len(costs)==63
        summary.append({"method":method,"normalized_rmse":float(np.sqrt(mse.mean())),
                        "target_normalized_rmse":np.sqrt(mse).tolist(),
                        "target_mae":np.mean([r["mae"] for r in rr],axis=0).tolist(),
                        "fold_rmse":[float(np.sqrt(np.mean(r["normalized_mse_by_target"]))) for r in rr],
                        "mean_unique_passes":float(np.mean(costs)),
                        "total_unique_passes":sum(costs)})
    obj={"schema":"phenoguard-conventional-comparators-v0.1",
         "scope":"POST_HOC_EXPOSED_DEVELOPMENT_ONLY",
         "original_selection_sha256":OLD_SHA,"script_sha256":sha(Path(__file__)),
         "original_replay_pass":True,"selection_invariance_pass":True,
         "new_fitting_on_development_only":True,"new_inference":False,
         "held_out_data_accessed":False,"gpu_calls":0,"provider_calls":0,
         "summary":summary,"records":records,
         "limits":["Two pre-specified conventional controls, not a novel method.",
                   "Same exposed cohort; no independent validation or latency claim.",
                   "Hybrid selected as a comparator following prior development results.",
                   "No hyperparameter, threshold, budget or recipe sweep."]}
    receipt(s.p.OUT/"conventional_comparators_v0.1.json",obj)
    print(json.dumps(summary,indent=2))
    print("PHENOGUARD_CONVENTIONAL_COMPARATORS_PASS=true")

if __name__=="__main__":
    os.umask(0o077)
    ap=argparse.ArgumentParser()
    ap.add_argument("task",choices=("exposures","comparators"))
    args=ap.parse_args()
    if not __debug__:
        raise RuntimeError("assertions must be enabled")
    if args.task=="exposures":
        exposures()
    else:
        if os.environ.get("OPENROUTER_API_KEY"):
            raise RuntimeError("remove provider credentials before CPU replay")
        comparators()
