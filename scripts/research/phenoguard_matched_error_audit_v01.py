"""Frozen matched-error development audit. Protocol f22e68ef422b7503c81b5110a4be518120890043."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import scipy
from scipy.special import ndtr,ndtri
R=[-.5,0,.5,.9,.75,.99]
D=[0,-2,-1,-.5,.5,1,2]
NAMES=['x','y','max','min','mean','contrast']
POLICIES=[f'{mode}_{n}' for mode in ['raw','rank0','robust'] for n in NAMES]+['bonferroni','expert','oracle']
B=9999;N=10000;BANKS=20

def draw(bank,stream,ri,di,n):
    rng=np.random.default_rng(np.random.SeedSequence([20261204,111,bank,stream,ri,di]))
    x,z=rng.standard_normal((2,n));rho=R[ri];d=D[di]
    return x+d,rho*x+np.sqrt(1-rho*rho)*z+d

def stats(x,y):
    a,b=np.abs(x),np.abs(y)
    return np.array([a,b,np.maximum(a,b),np.minimum(a,b),np.abs(x+y)/np.sqrt(2),np.abs(x-y)/np.sqrt(2)])
def pv(s):return 2*ndtr(-s)
def z(p,cap):return np.minimum(-ndtri(np.clip(p,2.2e-16,1)/2),cap)
def train(bank):
    return np.array([np.sort(stats(*draw(bank,0,r,0,B)),axis=1) for r in range(4)])
def rank(scores,bank):
    ps=np.array([[(1+B-np.searchsorted(c,s,side='left'))/(B+1) for c,s in zip(b,scores)] for b in bank])
    return ps[1],ps.max(axis=0)
def metrics(p,refs,nonnull):
    rej=p<=.05
    zz=z(p,5);zs=z(p,10)
    rewards=[];strict=[]
    for ref in refs:
        rewards.append((.9*np.exp(-np.abs(zz-z(ref,5)))+.1*(rej==nonnull)).mean(axis=1))
        strict.append(((rej==(ref<=.05))&(np.abs(zs-z(ref,10))<.5)).mean(axis=1))
    return rej.mean(axis=1),np.array(rewards),np.array(strict)
def main():
    out=Path(sys.argv[1]);assert not out.exists()
    a=np.zeros((BANKS,len(R),len(D),len(POLICIES)))
    rew=np.zeros((len(R),len(D),3,len(POLICIES)));strict=np.zeros_like(rew)
    for b in range(BANKS):
        cal=train(b)
        for ri,rho in enumerate(R):
            for di,d in enumerate(D):
                s=stats(*draw(b,1,ri,di,N));raw=pv(s);rank0,robust=rank(s,cal)
                expert=pv(s[4]/np.sqrt(1.9));oracle=pv(s[4]/np.sqrt(1+rho))
                p=np.vstack([raw,rank0,robust,np.minimum(1,2*raw[2]),expert,oracle]);assert np.all(np.isfinite(p)&(p>=0)&(p<=1))
                size,rr,ss=metrics(p,[raw[0],raw[1],expert],d!=0);a[b,ri,di]=size;rew[ri,di]+=rr/BANKS;strict[ri,di]+=ss/BANKS
        print('BANK_COMPLETE',b+1,flush=True)
    means=a.mean(axis=0);power=means[:4,1:].mean(axis=(0,1));ix={n:i for i,n in enumerate(POLICIES)}
    gates={'covered_robust_size':bool(means[:4,0,12:18].max()<=.055),'negative_control':bool(power[ix['robust_contrast']]<=.06),'expert_noninferiority_2pp':bool(power[ix['robust_mean']]>=power[ix['expert']]-.02),'single_null_failure':bool(means[3,0,ix['rank0_mean']]>.07)}
    rows=[]
    for i,n in enumerate(POLICIES):
        rows.append({'policy':n,'covered_max_null':float(means[:4,0,i].max()),'covered_mean_power':float(power[i]),'null_by_rho':means[:,0,i].tolist(),'bank_max_covered_null_min':float(a[:,:4,0,i].max(axis=1).min()),'bank_max_covered_null_max':float(a[:,:4,0,i].max(axis=1).max()),'reference_reward_means':rew[:4,:,:,i].mean(axis=(0,1)).tolist(),'reference_strict_means':strict[:4,:,:,i].mean(axis=(0,1)).tolist()})
    receipt={'scope':'CONSTRUCTED_MATCHED_ERROR_AUDIT_DEVELOPMENT','protocol':'f22e68ef422b7503c81b5110a4be518120890043','runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'numpy':np.__version__,'scipy':scipy.__version__,'rho':R,'delta':D,'policies':POLICIES,'reference_order':['x','y','expert'],'banks':BANKS,'calibration_per_rho_bank':B,'evaluation_per_cell_bank':N,'evaluation_worlds':BANKS*len(R)*len(D)*N,'calibration_worlds':BANKS*4*B,'gates':gates,'all_gates_pass':all(gates.values()),'robust_minus_expert_power':float(power[ix['robust_mean']]-power[ix['expert']]),'rows':rows,'rejection_by_rho_delta':means.tolist(),'reward_by_rho_delta_reference':rew.tolist(),'strict_by_rho_delta_reference':strict.tolist(),'model_calls':0,'actual_keys_accessed':0,'limitations':['Hand-designed statistics, not agent results.','Rank guarantee marginal over bank and observation at covered null values only.','Oracle uses true nuisance; no superiority claim from equivalence.','Numeric training proxy uses stable z transform; no parser invocation.']}
    with out.open('x') as f:json.dump(receipt,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'gates':gates,'power_delta':receipt['robust_minus_expert_power'],'rows':rows},indent=2));print('RECEIPT_SHA256='+hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':main()
