"""Sprint 82 synthetic full-scorer parity. Upstream source stays external."""
import hashlib
import importlib.util
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.stats import norm

BLOB = "2578fc4c1ea7adf34f26f7fdd675cc0f0ef403f9"
TOL = 1e-12

def blob(path):
    b = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()

def require(condition, msg):
    if not condition:
        raise ValueError(msg)

def z(p):
    return min(float(norm.ppf(1 - max(1e-300,min(1-1e-10,p))/2)),5)

def main():
    require(len(sys.argv)==3,"usage: runner upstream_reward.py receipt.json")
    src, out = map(Path,sys.argv[1:])
    require(not out.exists(),"receipt exists")
    require(blob(src)==BLOB,"upstream blob mismatch")
    spec=importlib.util.spec_from_file_location("pinned_fisher_reward",src)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    checks=0
    maxerr=0.0
    def trial(p, ref, effect, reject=None, fmt=True):
        nonlocal checks,maxerr
        if reject is None:
            reject=p<=.05
        decision="reject" if reject else "fail to reject"
        response=("<think>synthetic fixture</think><code>pass</code>" if fmt else "") + "<answer>FINAL ANSWER: p-value = "+repr(float(p))+"\n"+decision+" the null hypothesis.</answer>"
        key=json.dumps({"p_value_correct":float(ref),"true_effect_type":"non_null" if effect else "null"})
        result=mod.compute_fisher_reward(response,key,100)
        pred=1e-300 if p==0 else p
        pr=.9*math.exp(-abs(z(pred)-z(ref)))
        cr=.1*float(reject==effect and not (reject and pred>.05+.005 or not reject and pred<.05-.005))
        expected={"total_score":pr+cr if fmt else 0.0,"pvalue_reward":pr,"conclusion_reward":cr,
                  "extracted_pvalue":pred,"format_ok":float(fmt)}
        for k,v in expected.items():
            err=abs(result[k]-v)
            maxerr=max(maxerr,err)
            require(err<=TOL, f"parity mismatch {k} p={p} ref={ref} effect={effect}: {result[k]} vs {v}")
        checks+=1
    grid=[0.,1e-300,1e-20,1e-10,1e-6,.01,.044999,.045,.049999,.05,.050001,.055,.055001,.2,.5,.99,1.]
    for p,ref,effect in itertools.product(grid,grid,(False,True)):
        trial(p,ref,effect)
    grid_count=checks
    for p in grid:
        for effect,reject,fmt in itertools.product((False,True),repeat=3):
            trial(p,.2,effect,reject,fmt)
    edge_count=checks-grid_count
    for r,delta in itertools.product((1,2,4,16),(0,1,2,3)):
        rng=np.random.default_rng(np.random.SeedSequence([20261204,r,delta]))
        se_c=np.sqrt((1+r)/80)
        se_e=np.sqrt(1/(20*(1+1/r)))
        theta=delta*se_e
        # Draw the full original vector so x2 uses the same RNG position.
        x1=theta+rng.standard_normal(200000)/np.sqrt(20)
        x2=theta+rng.standard_normal(200000)*np.sqrt(r/20)
        pc=2*norm.sf(np.abs((x1+x2)/2/se_c))
        pe=2*norm.sf(np.abs((x1+x2/r)/(1+1/r)/se_e))
        for c,e in zip(pc[:64],pe[:64]):
            for p,ref in ((c,c),(e,c),(c,e),(e,e)):
                trial(float(p),float(ref),delta!=0)
    result={"scope":"SYNTHETIC_FULL_SCORER_PARITY","upstream_blob":BLOB,
            "runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "grid_cases":grid_count,"format_consistency_cases":edge_count,
            "gaussian_cases":checks-grid_count-edge_count,"total_cases":checks,
            "max_abs_error":maxerr,"tolerance":TOL,"pass":True,
            "no_actual_answer_keys":True,"new_model_calls":0,
            "limitations":["Fixed synthetic report syntax; not general parser correctness.",
            "Scorer invocation checks numerical reward, not execution or validity of reported code."]}
    with out.open("x") as f:
        json.dump(result,f,indent=2);f.write("\n")
    print(json.dumps(result,indent=2))
    print("RECEIPT_SHA256="+hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=="__main__":
    main()
