"""Calibration-constrained policy selection baseline; protocol 61b26cdcb39394b985cb2f367a46c6e928192f3d."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import scipy
from scipy.stats import beta, gamma, norm

N = 30000
POLICIES = ('C','E','min','max','bonferroni','constant_reject','constant_nonreject')
FAMILIES = ('gaussian','exponential')
DELTAS = (-3,-2,-1,0,1,2,3)

def z(p):
    return np.minimum(norm.ppf(1-np.clip(p,1e-300,1-1e-10)/2),5)

def upper(k):
    return float(beta.ppf(1-.05/len(POLICIES),k+1,N-k)) if k<N else 1.

def cell(f,s,d):
    rng=np.random.default_rng(np.random.SeedSequence([20261204,88,f,s,d+3]))
    if f==0:
        x1=d*.2+rng.standard_normal(N)/np.sqrt(20)
        x2=d*.2+rng.standard_normal(N)*np.sqrt(4/20)
        c=2*norm.sf(np.abs((x1+x2)/.5))
        e=2*norm.sf(np.abs((x1+x2/4)/.25))
    else:
        n=51; rate=np.exp(d/np.sqrt(n))
        x=rng.exponential(1/rate,(N,n))
        u=-np.expm1(-np.partition(x,25,axis=1)[:,25]); total=x.sum(axis=1)
        c=2*np.minimum(beta.cdf(u,26,26),beta.sf(u,26,26))
        e=2*np.minimum(gamma.cdf(total,n),gamma.sf(total,n))
    lo=np.minimum(c,e)
    p=np.stack([c,e,lo,np.maximum(c,e),np.minimum(1,2*lo),np.full(N,.001),np.ones(N)])
    reject=p<=.05; correct=reject==(d!=0)
    a=np.exp(-np.abs(z(p)-z(c))); b=np.exp(-np.abs(z(p)-z(e)))
    vals={}
    for i,name in enumerate(POLICIES):
        k=int(reject[i].sum())
        vals[name]={'reject':k/N,'upper':upper(k) if d==0 else None,'single':float((.9*a[i]+.1*correct[i]).mean()),'multi':float((.9*np.maximum(a[i],b[i])+.1*correct[i]).mean()),'effect':float(correct[i].mean())}
    return vals

def aggregate(cells):
    return {p:{'size':cells['0'][p]['reject'],'size_upper':cells['0'][p]['upper'],'power':float(np.mean([cells[str(d)][p]['reject'] for d in DELTAS if d])),**{m:{'null':cells['0'][p][m],'alt':float(np.mean([cells[str(d)][p][m] for d in DELTAS if d]))} for m in ('single','multi','effect')}} for p in POLICIES}

def select(dev,ev,bank,q):
    chosen={m:max(bank,key=lambda p:(1-q)*dev[p][m]['null']+q*dev[p][m]['alt']) for m in ('single','multi','effect')}
    chosen['unconstrained_power']=max(bank,key=lambda p:dev[p]['power'])
    eligible=[p for p in bank if dev[p]['size_upper']<=.06]
    chosen['constrained_power']=max(eligible,key=lambda p:dev[p]['power']) if eligible else None
    chosen.update({'fixed_C':'C','fixed_E':'E','fixed_bonferroni':'bonferroni'})
    return {m:None if p is None else {'policy':p,'size':ev[p]['size'],'size_upper':ev[p]['size_upper'],'power':ev[p]['power']} for m,p in chosen.items()}

def main():
    out=Path(sys.argv[1]); assert not out.exists()
    results={}; gates={}
    for f,family in enumerate(FAMILIES):
        splits=[{str(d):cell(f,s,d) for d in DELTAS} for s in (0,1)]
        dev,ev=map(aggregate,splits)
        selections={label:{str(q):select(dev,ev,bank,q) for q in (.1,.5,.9)} for label,bank in [('full',POLICIES),('oracle_removed_constants',POLICIES[:5])]}
        primary=selections['full']['0.5']; a=primary['constrained_power']; b=primary['single']
        gates[family]={'size':a is not None and a['size']<=.06,'power_gain':a is not None and a['power']-b['power']>=.05}
        results[family]={'development_cells':splits[0],'evaluation_cells':splits[1],'development_aggregate':dev,'evaluation_aggregate':ev,'selections':selections}
    receipt={'scope':'CONSTRUCTED_CLASSICAL_SELECTION_BASELINE','protocol':'61b26cdcb39394b985cb2f367a46c6e928192f3d','runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,'n_per_cell':N,'gates':gates,'screen_pass':all(all(g.values()) for g in gates.values()),'results':results}
    with out.open('x') as f: json.dump(receipt,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps({'gates':gates,'screen_pass':receipt['screen_pass'],'primary':{f:r['selections']['full']['0.5'] for f,r in results.items()},'prevalence':{f:{q:{m:v['policy'] if v else None for m,v in a.items()} for q,a in r['selections']['full'].items()} for f,r in results.items()}},indent=2))
    print('RECEIPT_SHA256='+hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__': main()
