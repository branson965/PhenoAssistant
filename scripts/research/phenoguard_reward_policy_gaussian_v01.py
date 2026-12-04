"""Development screen registered in ffd0b2cf20a9698c3e1e5bde4d074dc02024d6f2."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import scipy
from scipy.stats import norm

N = 200_000
ALPHA = .05
SEED = 20261204

def score_z(p):
    return np.minimum(norm.ppf(1 - np.clip(p, 1e-300, 1 - 1e-10) / 2), 5)

def paired_summary(x):
    m = float(np.mean(x))
    se = float(np.std(x, ddof=1) / np.sqrt(len(x)))
    return {"mean": m, "mc95": [m-1.96*se, m+1.96*se]}

def power(mu):
    c = norm.isf(ALPHA / 2)
    return float(norm.sf(c-mu) + norm.cdf(-c-mu))

def cell(r, delta):
    rng = np.random.default_rng(np.random.SeedSequence([SEED,r,delta]))
    se_c = np.sqrt((1+r)/80)
    se_e = np.sqrt(1/(20*(1+1/r)))
    theta = delta*se_e
    x1 = theta + rng.standard_normal(N)/np.sqrt(20)
    x2 = theta + rng.standard_normal(N)*np.sqrt(r/20)
    pc = 2*norm.sf(np.abs((x1+x2)/2/se_c))
    pe = 2*norm.sf(np.abs((x1+x2/r)/(1+1/r)/se_e))
    dc, de = pc <= ALPHA, pe <= ALPHA
    cc, ce = (dc == (delta != 0)).astype(float), (de == (delta != 0)).astype(float)
    match = np.exp(-np.abs(score_z(pc)-score_z(pe)))
    rc, re = .9+.1*cc, .9*match+.1*ce
    sc, se = .9*match+.1*cc, .9+.1*ce
    return {"r":r,"delta":delta,"n":N,"se_c":float(se_c),"se_e":float(se_e),
            "analytic_rejection_c":power(theta/se_c),"analytic_rejection_e":power(delta),
            "rejection_c":float(dc.mean()),"rejection_e":float(de.mean()),
            "reward_c":float(rc.mean()),"reward_e":float(re.mean()),
            "reward_gap_c_minus_e":paired_summary(rc-re),
            "swap_gap_c_minus_e":paired_summary(sc-se),
            "effect_only_gap_c_minus_e":paired_summary(cc-ce),
            "canonical_match_penalty":float(.9*np.mean(1-match))}

def main():
    out = Path(sys.argv[1])
    if out.exists():
        raise FileExistsError(out)
    rows = [cell(r,d) for r in (1,2,4,16) for d in (0,1,2,3)]
    p = next(x for x in rows if (x['r'],x['delta'])==(4,2))
    null = next(x for x in rows if (x['r'],x['delta'])==(4,0))
    gates = {"power_gap_gt_005":p['analytic_rejection_e']-p['analytic_rejection_c']>.05,
             "reward_gap_lower_gt_005":p['reward_gap_c_minus_e']['mc95'][0]>.05,
             "null_calibration":max(abs(null[k]-.05) for k in ('rejection_c','rejection_e'))<=.0025,
             "equal_variance":all(max(abs(x['reward_gap_c_minus_e']['mean']),abs(x['rejection_c']-x['rejection_e']))<=1e-10 for x in rows if x['r']==1),
             "reference_swap":p['swap_gap_c_minus_e']['mean']<0}
    result = {"scope":"CONSTRUCTED_DEVELOPMENT_SCREEN", "protocol_commit":"ffd0b2cf20a9698c3e1e5bde4d074dc02024d6f2",
              "numpy":np.__version__,"scipy":scipy.__version__,"python":sys.version,
              "runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "gates":gates,"screen_pass":all(gates.values()),"rows":rows}
    with out.open('x') as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({"gates":gates,"primary":p,"primary_null":null,"screen_pass":result['screen_pass']},indent=2))
    print('RECEIPT_SHA256='+hashlib.sha256(out.read_bytes()).hexdigest())

if __name__ == '__main__':
    main()
