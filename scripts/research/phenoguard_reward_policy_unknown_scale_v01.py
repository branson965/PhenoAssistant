"""Unknown-scale development screen registered in 81d54f21cde278fc8010253bcf8f408d3c3eda06."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import scipy
from scipy.stats import binom, norm, t, nct

N=100000
ALPHA=.05

def summary(x):
    m=float(np.mean(x)); se=float(np.std(x,ddof=1)/np.sqrt(len(x)))
    return {"mean":m,"mc95":[m-1.96*se,m+1.96*se]}

def z(p):
    return np.minimum(norm.ppf(1-np.clip(p,1e-300,1-1e-10)/2),5)

def cell(n,delta):
    k=np.arange(n+1); s=np.abs(2*k-n)
    prob=binom.pmf(k,n,.5)
    gt=np.array([prob[s>v].sum() for v in s]); eq=np.array([prob[s==v].sum() for v in s])
    theta=delta/np.sqrt(n)
    alt=binom.pmf(k,n,norm.cdf(theta))
    ac=float(alt@np.clip((ALPHA-gt)/eq,0,1))
    au=float(alt@((gt+eq)<=ALPHA))
    crit=t.isf(ALPHA/2,n-1)
    ae=float(nct.sf(crit,n-1,delta)+nct.cdf(-crit,n-1,delta))
    rng=np.random.default_rng(np.random.SeedSequence([20261204,82,n,int(2*delta)]))
    cs=[]; es=[]; us=[]; gaps=[]; swaps=[]; matches=[]
    for _ in range(N//5000):
        x=rng.normal(theta,1,(5000,n)); idx=(x>0).sum(axis=1)
        pc=gt[idx]+rng.random(len(x))*eq[idx]
        pe=2*t.sf(np.abs(x.mean(axis=1)/(x.std(axis=1,ddof=1)/np.sqrt(n))),n-1)
        dc=pc<=ALPHA; de=pe<=ALPHA
        cc=(dc==(delta!=0)).astype(float); ce=(de==(delta!=0)).astype(float)
        a=1-np.exp(-np.abs(z(pc)-z(pe)))
        cs.append(dc); es.append(de); us.append((gt[idx]+eq[idx])<=ALPHA)
        gaps.append(.9*a+.1*(cc-ce)); swaps.append(-.9*a+.1*(cc-ce)); matches.append(a)
    c,e,u,g,sw,a=map(np.concatenate,(cs,es,us,gaps,swaps,matches))
    return {"n":n,"delta":delta,"datasets":N,"analytic_sign":ac,"analytic_t":ae,"analytic_unrandomized_sign":au,"observed_sign":float(c.mean()),"observed_t":float(e.mean()),"observed_unrandomized_sign":float(u.mean()),"reward_gap_c_minus_e":summary(g),"swap_gap_c_minus_e":summary(sw),"effect_only_gap_c_minus_e":summary((c.astype(float)-e.astype(float))*(1 if delta else -1)),"canonical_match_penalty":float(.9*a.mean())}

def main():
    out=Path(sys.argv[1]); assert not out.exists()
    rows=[cell(n,d) for n in (20,50,100) for d in (0,.5,1,2,3)]
    p=next(r for r in rows if r['n']==50 and r['delta']==2)
    q=next(r for r in rows if r['n']==50 and r['delta']==0)
    gates={"power_gap":p['analytic_t']-p['analytic_sign']>.05,"reward_gap":p['reward_gap_c_minus_e']['mc95'][0]>.05,"reference_swap":p['swap_gap_c_minus_e']['mean']<0,"observed_size":max(abs(q[k]-.05) for k in ('observed_sign','observed_t'))<=.003,"exact_size":all(max(abs(r[k]-.05) for k in ('analytic_sign','analytic_t'))<=1e-10 for r in rows if r['delta']==0)}
    receipt={"scope":"CONSTRUCTED_UNKNOWN_SCALE_DEVELOPMENT_SCREEN","protocol":"81d54f21cde278fc8010253bcf8f408d3c3eda06","runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"numpy":np.__version__,"scipy":scipy.__version__,"python":sys.version,"gates":gates,"screen_pass":all(gates.values()),"rows":rows}
    with out.open('x') as f: json.dump(receipt,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps({"primary":p,"null":q,"gates":gates,"screen_pass":receipt['screen_pass']},indent=2)); print('RECEIPT_SHA256='+hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=='__main__': main()
