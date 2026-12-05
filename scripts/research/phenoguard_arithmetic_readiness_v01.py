"""Internal AI-assisted diagnostic qualification. Existing exposed scores only.
No model fitting, inference, new images/masks, prospective split or approval.
Bootstrap intervals are descriptive sensitivity, not independent confirmation.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
ST=ROOT/"data/_staging"
SOURCES={
 "pack":("phenoguard_diagnostic_evidence_pack_v0.1.json","22817c3ed0a53f28b46352b82d8c48f0c803f3473d951d2b08f9d13468b96d25"),
 "risk":("phase8_task_risk_conventional_baseline_v0.1.json","0b2c3cce180a6e566f116ab80610c409bb7a788f28372e491d203331ff4bdc2c"),
 "exposure":("phenoguard_exposure_exclusion_receipt_v0.1.json","177db3cba1126dd7025af210a0c6d21f1117afc44ae795f80292c3ec17bd527a"),
 "ara":("phenoleaf_ts_reciprocal_v0.1/report.json","9be2b13316325f0959db50e5361b0d06ad39fd2469101615006c4a87ca78be5d"),
 "manifest":("phenoleaf_ts_reciprocal_v0.1/manifest.json","b3461d3eb709987adac3e3126d6f5fc8970dcba50c3d0808bc02c45023fb4d93"),
}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(k):
    path,h=SOURCES[k];p=ST/path
    if sha(p)!=h: raise ValueError("source drift: "+k)
    return json.loads(p.read_text())

def decomposition(a,b,tol=.1):
    # Areas are in pixels. This is an algebraic identity, not a model.
    u,v=float(a["reference_union_area_px"]),float(b["reference_union_area_px"])
    p,q=float(a["projected_union_area_px"]),float(b["projected_union_area_px"])
    if min(u,v)<=0 or min(p,q)<0: raise ValueError("invalid area")
    e0,e1=(p-u)/u,(q-v)/v
    ratio=v/u
    signed=(q-p-(v-u))/u
    assert math.isclose(signed,ratio*e1-e0,abs_tol=1e-10,rel_tol=1e-10)
    bound=abs(e0)+ratio*abs(e1)
    assert abs(signed)<=bound+1e-10
    ok=abs(e0)<=tol and abs(e1)<=tol
    if ok: assert abs(signed)<=tol*(1+ratio)+1e-10
    ce0=a["predicted_instances"]-a["reference_instances"]
    ce1=b["predicted_instances"]-b["reference_instances"]
    return {"initial_relative_error":e0,"final_relative_error":e1,"reference_area_ratio":ratio,
            "signed_change_error_initial":signed,"signed_change_error_sum":signed/(1+ratio),
            "actual_triangle_bound_initial":bound,
            "tolerance_implied_bound_initial":tol*(1+ratio),
            "endpoints_within":ok,"change_outside":abs(signed)>tol,
            "opposite_endpoint_error_signs":e0*e1<0,
            "count_endpoints_within":abs(ce0)<=2 and abs(ce1)<=2,
            "count_change_outside":abs(ce1-ce0)>2}

def selftest():
    def m(r,p): return {"reference_union_area_px":r,"projected_union_area_px":p,"reference_instances":10,"predicted_instances":10}
    r=decomposition(m(100,90),m(500,550))
    assert r["endpoints_within"] and r["change_outside"]
    assert math.isclose(r["signed_change_error_initial"],.6)
    assert math.isclose(r["signed_change_error_sum"],.1)
    r=decomposition(m(100,100),m(500,500))
    assert r["signed_change_error_initial"]==0 and not r["change_outside"]
    print("ARITHMETIC_SELFTEST_PASS=true")

def metrics(rows):
    n=len(rows); accepted=[r for r in rows if r["endpoints_within"]]
    bad=[r for r in accepted if r["change_outside"]]
    return {"plants":n,"both_endpoints_within":len(accepted),"change_outside":sum(r["change_outside"] for r in rows),
            "endpoints_within_change_outside":len(bad),
            "conditional_change_failure":len(bad)/len(accepted) if accepted else None,
            "conditional_failure_opposite_signs":sum(r["opposite_endpoint_error_signs"] for r in bad),
            "conditional_failure_same_or_zero_sign":sum(not r["opposite_endpoint_error_signs"] for r in bad),
            "mean_abs_change_error_initial":float(np.mean([abs(r["signed_change_error_initial"]) for r in rows])),
            "mean_abs_change_error_sum":float(np.mean([abs(r["signed_change_error_sum"]) for r in rows])),
            "median_reference_area_ratio":float(np.median([r["reference_area_ratio"] for r in rows])),
            "count_endpoints_within_change_outside":sum(r["count_endpoints_within"] and r["count_change_outside"] for r in rows)}

def bootstrap(groups):
    # Equal plant weighting within each draw; whole genotype clusters resampled.
    gen=sorted(groups);rng=np.random.default_rng(20261130)
    totals=np.asarray([[len(groups[g]),sum(r["endpoints_within"] for r in groups[g]),
                       sum(r["change_outside"] for r in groups[g]),
                       sum(r["endpoints_within"] and r["change_outside"] for r in groups[g])] for g in gen])
    draws=totals[rng.integers(0,len(gen),size=(10000,len(gen)))].sum(axis=1)
    vals={"change_outside_fraction":draws[:,2]/draws[:,0],
          "endpoints_within_change_outside_fraction":draws[:,3]/draws[:,0],
          "conditional_change_failure":draws[draws[:,1]>0,3]/draws[draws[:,1]>0,1]}
    return {k:{"p025":float(np.quantile(v,.025)),"p975":float(np.quantile(v,.975)),"draws":len(v)} for k,v in vals.items() if len(v)}

def main():
    os.umask(0o077)
    if not __debug__: raise RuntimeError("assertions must be enabled")
    selftest()
    pack=read("pack");read("risk");exposure=read("exposure")
    report=read("ara");manifest=read("manifest")
    assert not exposure["test_split_assigned"] and not exposure["checkpoint_training_overlap_cleared"]
    cases={r["case"]:r for r in manifest["cases"]}
    assert len(cases)==len(report["rows"])==189
    assert set(cases)=={r["case"] for r in report["rows"]}
    plants=defaultdict(dict)
    for r in report["rows"]:
        c=cases[r["case"]]
        k=(c["genotype"],c["replicate"])
        b=c["time_bin"]
        assert b not in plants[k]
        m=r["models"]["arabidopsis_mask2former"]["metrics"]
        assert m["structurally_accepted"]
        plants[k][b]=m
    assert len(plants)==63 and len({k[0] for k in plants})==21
    assert all(set(v)=={"early","middle","late"} for v in plants.values())
    assert set(plants)=={tuple(g) for g in exposure["development_groups"]}
    results={}
    for a,b in (("early","middle"),("middle","late"),("early","late")):
        groups=defaultdict(list)
        for (g,p),v in sorted(plants.items()):
            groups[g].append(decomposition(v[a],v[b]))
        rows=[r for v in groups.values() for r in v]
        summary=metrics(rows)
        old=pack["temporal"][a+"_to_"+b]
        assert summary["change_outside"]==old["area_change_error_above_10pct_initial"]
        assert summary["endpoints_within_change_outside"]==old["area_endpoints_within_but_change_error"]
        assert summary["count_endpoints_within_change_outside"]==old["count_endpoints_within_but_change_error"]
        assert math.isclose(summary["mean_abs_change_error_initial"],old["mean_normalized_area_change_error"],rel_tol=1e-10)
        results[a+"_to_"+b]={"descriptive":summary,"genotype_cluster_bootstrap":bootstrap(groups)}
    candidates=Counter(g for g,p in exposure["candidate_groups"])
    assert sum(candidates.values())==253 and len(candidates)==21
    # Feasibility only; do not assign plant IDs or choose a split.
    balance={"candidate_plants":253,"genotypes":21,"min_per_genotype":min(candidates.values()),
             "max_per_genotype":max(candidates.values()),"counts_histogram":dict(sorted(Counter(candidates.values()).items())),
             "feasibility_by_calibration_quota":[{"hypothetical_per_genotype":k,
                 "all_genotypes_can_leave_at_least_one_test":all(n>k for n in candidates.values()),
                 "calibration_count_if_feasible":21*k,"remaining_count_if_feasible":253-21*k} for k in (2,3,4,5,6)]}
    obj={"scope":"POST_HOC_ARITHMETIC_AND_DESCRIPTIVE_CLUSTER_SENSITIVITY",
         "source_hashes":{k:v[1] for k,v in SOURCES.items()},"script_sha256":sha(Path(__file__)),
         "trajectory":results,"metadata_balance":balance,"bootstrap_seed":20261130,"bootstrap_draws":10000,
         "scientific_tolerances_approved":False,"test_split_assigned":False,
         "held_out_data_accessed":False,"new_fitting":False,"gpu_calls":0,"provider_calls":0,
         "limitations":["Endpoint error propagation is algebra, not a new method or proof of a failure mechanism.",
                        "Descriptive 10% and two-leaf cutoffs are not approved tolerances.",
                        "Sum normalization is a scale sensitivity check, not an alternative primary endpoint.",
                        "Bootstrap resamples observed genotypes; no independent confirmation or guarantee.",
                        "Calibration quotas are hypothetical and not a split or power calculation."]}
    out=ST/"phenoguard_arithmetic_readiness_v0.1.json"
    payload=json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if out.exists():
        if out.read_text()!=payload: raise ValueError("existing receipt differs")
    else:
        with out.open("x") as f:f.write(payload)
    print(json.dumps(obj,indent=2))
    print("RECEIPT_SHA256="+sha(out))
    print("PHENOGUARD_ARITHMETIC_READINESS_PASS=true")
if __name__=="__main__":main()
