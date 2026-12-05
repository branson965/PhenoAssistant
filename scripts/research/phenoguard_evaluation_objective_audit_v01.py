"""Post-hoc replay of six previously generated synthetic conditions, protocol 3e55f167."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import scipy
from scipy.stats import norm, binom, t, beta, gamma


def z_eval(p):
    p = np.asarray(p, dtype=float)
    if not np.all(np.isfinite(p) & (p >= 0) & (p <= 1)):
        raise ValueError('invalid p')
    return np.minimum(norm.ppf(1 - np.maximum(p, 2.2e-16) / 2), 10.)


def metrics(p, ref):
    raw = (p <= .05) == (ref <= .05)
    strict = raw & (np.abs(z_eval(p) - z_eval(ref)) < .5)
    return {'raw': float(raw.mean()), 'strict': float(strict.mean())}


def gaussian(d):
    rng = np.random.default_rng(np.random.SeedSequence([20261204,4,d]))
    x1 = d*.2 + rng.standard_normal(200000)/np.sqrt(20)
    x2 = d*.2 + rng.standard_normal(200000)*np.sqrt(4/20)
    return 2*norm.sf(np.abs((x1+x2)/.5)), 2*norm.sf(np.abs((x1+x2/4)/.25))


def unknown_scale(d):
    n=50; k=np.arange(n+1); s=np.abs(2*k-n)
    prob=binom.pmf(k,n,.5)
    gt=np.array([prob[s>v].sum() for v in s]); eq=np.array([prob[s==v].sum() for v in s])
    rng=np.random.default_rng(np.random.SeedSequence([20261204,82,n,2*d]))
    a=[]; b=[]
    for _ in range(20):
        x=rng.normal(d/np.sqrt(n),1,(5000,n)); idx=(x>0).sum(axis=1)
        a.append(gt[idx]+rng.random(len(x))*eq[idx]); b.append(2*t.sf(np.abs(x.mean(axis=1)/(x.std(axis=1,ddof=1)/np.sqrt(n))),n-1))
    return np.concatenate(a),np.concatenate(b)


def exponential(d):
    n=51; rng=np.random.default_rng(np.random.SeedSequence([20261204,86,n,d+3])); a=[]; b=[]
    for _ in range(20):
        x=rng.exponential(1/np.exp(d/np.sqrt(n)),(5000,n)); u=-np.expm1(-np.partition(x,25,axis=1)[:,25]); total=x.sum(axis=1)
        a.append(2*np.minimum(beta.cdf(u,26,26),beta.sf(u,26,26))); b.append(2*np.minimum(gamma.cdf(total,n),gamma.sf(total,n)))
    return np.concatenate(a),np.concatenate(b)


def main():
    out=Path(sys.argv[1]); assert not out.exists()
    assert z_eval(1)==0 and z_eval(0)==z_eval(2.2e-16)
    assert metrics(np.array([.049]), np.array([.051])) == {'raw':0.,'strict':0.}
    assert metrics(np.array([.05]), np.array([.05])) == {'raw':1.,'strict':1.}
    assert metrics(np.array([.9]), np.array([.1])) == {'raw':1.,'strict':0.}
    rows=[]
    for name,fun in [('gaussian',gaussian),('unknown_scale',unknown_scale),('exponential',exponential)]:
        for d in (0,2):
            c,e=fun(d); dc=c<=.05; de=e<=.05
            row={'family':name,'delta':d,'n_replayed':len(c),'observed_rejection_C':float(dc.mean()),'observed_rejection_E':float(de.mean()),'effect_accuracy_C':float((dc==(d!=0)).mean()),'effect_accuracy_E':float((de==(d!=0)).mean()),'C_reference':{'C':metrics(c,c),'E':metrics(e,c)},'E_reference':{'C':metrics(c,e),'E':metrics(e,e)}}
            assert row['C_reference']['C']==row['E_reference']['E']=={'raw':1.,'strict':1.}
            assert row['C_reference']['E']==row['E_reference']['C']
            rows.append(row)
    analytic={'gaussian':{0:(.05,.05),2:(.35962248626120336,.5160052739761747)},'unknown_scale':{0:(.05,.05),2:(.34783264354117055,.5003516268655249)},'exponential':{0:(.05,.05),2:(.24864124630992684,.47633714074791533)}}
    for row in rows:
        row['analytic_rejection_C'],row['analytic_rejection_E']=analytic[row['family']][row['delta']]
    receipt={'scope':'POSTHOC_SYNTHETIC_METRIC_REPLAY','protocol':'3e55f167218c42a3b7abf410f80c58a93d241050','source_evaluator_blob':'de1fade61c26cfabecba87d62b81386650e81d75','runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,'rows':rows,'actual_keys_accessed':0,'new_model_calls':0,'full_evaluator_parity':False,'limitations':['Constructed references; original random streams replayed, not new independent evidence.','Raw and Strict implemented numerically, no full upstream evaluator invocation.','Analytic rejection values transcribed from previously verified receipts, not independently derived by this runner.']}
    with out.open('x') as f: json.dump(receipt,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(receipt,indent=2)); print('RECEIPT_SHA256='+hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=='__main__': main()
