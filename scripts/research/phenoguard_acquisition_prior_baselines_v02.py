"""Class 2 baseline screen: exposed ReLeaf calibration finite population only.
No LLM knowledge prior tested, no independent validation.
Minimum 2 labels per stratum, budget 60; exact design variance using private
finite-population residuals for evaluation only. Transfer prior trained on
other species, excluding every species sharing a session with target.
"""
from pathlib import Path
from collections import defaultdict
import hashlib,json,os,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_releaf_calibration_benchmark_v01 as cal
BASE=cal.ST
OUT=BASE/"releaf_acquisition_prior_baselines_v0.2"
P=ROOT/"data/_staging/phenoguard_round2_preflight_v0.1/receipt.json"
S=cal.OUT/"measurement_score.json"
PIN="a6eb152678ec40f676518c71a3be48c0281d767c5678d2ced4bd576e139cc749"
SCORE="fb81dc0ba441521a9e683b98c6582573fd1aeb185f2d09d08019b04f6c8db953"
need,sha,read,write=cal.need,cal.sha,cal.read,cal.write
BUDGET=60
def allocate(sd,N,budget):
    sd=np.asarray(sd,float);N=np.asarray(N,int)
    need(np.isfinite(sd).all() and (sd>=0).all() and (N>=2).all() and 2*len(N)<=budget<=N.sum(),"allocation shape")
    k=np.full(len(N),2,int);W=N/N.sum()
    for _ in range(budget-int(k.sum())):
        priority=np.where(k<N,W**2*sd**2/(k*(k+1)),-np.inf)
        k[int(np.argmax(priority))]+=1
    need(k.sum()==budget and (k<=N).all(),"allocation inventory")
    return k
def variance(sd,N,k):
    W=N/N.sum()
    return float(np.sum(W**2*sd**2*(1/k-1/N)))
def selftest():
    N=np.array([5,5,5]);sd=np.array([1.,2.,3.]);k=allocate(sd,N,10)
    import itertools
    possible=[np.array(z) for z in itertools.product(range(2,6),repeat=3) if sum(z)==10]
    need(abs(variance(sd,N,k)-min(variance(sd,N,z) for z in possible))<1e-12,"integer oracle")
    print("ACQUISITION_BASELINE_SELFTEST_PASS=true")
def main():
    os.umask(0o077);selftest()
    need(not OUT.exists(),"preserve previous output")
    p=read(P,PIN);s=read(S,SCORE)
    need(p["scope"]=="EXPOSED_DEVELOPMENT_ONLY" and s["scope"]=="CALIBRATION_ONLY_PUBLISHED_REFERENCE_AGREEMENT" and s["registered"]==s["scoreable"]==100 and not s["evaluation_access"],"source scope")
    # Existing C1 export verified through its receipt, for signed native-unit errors.
    import csv
    c=ROOT/"data/_staging/c1_dev_v0.1"
    r=read(c/"receipt.json","68e5a66bfb9807c2056fcd9f7fd8181d35bc287fd6b3b3b121c1b35f30aeca1d")
    f=c/"releaf/units.csv";need(sha(f)==r["files"]["releaf/units.csv"],"export drift")
    by={v["id"]:v for v in s["rows"]};data=defaultdict(dict)
    with f.open(newline="") as stream:
        for v in csv.DictReader(stream):
            i=v["unit_id"];need(v["source"]=="releaf" and i in by and v["group_id"]==by[i]["group"] and v["quantity"] not in data[i],"row drift")
            data[i][v["quantity"]]=[float(v["reference"]),float(v["prediction"])]
    need(len(data)==100 and all(len(v)==2 for v in data.values()),"export inventory")
    species=sorted({str(v["species"]) for v in by.values()});need(len(species)==20,"species count")
    members=[[i for i in sorted(by) if str(by[i]["species"])==z] for z in species]
    N=np.array([len(v) for v in members]);need((N==5).all(),"stratum size")
    sessions=[{by[i]["group"] for i in ids} for ids in members]
    X=[]
    for ids in members:
        x=np.array([by[i]["features"] for i in ids])
        X.append(np.r_[x.mean(0),x.std(0)])
    X=np.array(X)
    result={}
    for quantity in ("count","projected_union_image_fraction"):
        vals=[np.array([data[i][quantity] for i in ids]) for ids in members]
        sd=np.array([(v[:,1]-v[:,0]).std(ddof=1) for v in vals])
        need(np.allclose(sd,p["releaf"]["quantities"][quantity]["class2"]["residual_sd"]),"oracle replay")
        floor=1. if quantity=="count" else .001
        prior=[]
        train_counts=[]
        for j in range(len(species)):
            tr=np.array([i!=j and not bool(sessions[i]&sessions[j]) for i in range(len(species))])
            need(tr.sum()>=5,"too few transfer species")
            model=cal.fit(X[tr],np.log(np.maximum(sd[tr],floor))[:,None],np.ones(tr.sum()))
            z=float(np.exp(cal.pred(model,X[j:j+1]).item()));prior.append(z);train_counts.append(int(tr.sum()))
        observed={
          "uniform":np.ones(len(N)),
          "prediction_dispersion":np.maximum(floor,np.array([v[:,1].std(ddof=1) for v in vals])),
          "inverse_mean_confidence":np.maximum(.01,1-X[:,0]),
          "inverse_min_confidence":np.maximum(.01,1-X[:,1]),
          "transfer_ridge_other_species_no_shared_sessions":np.array(prior),
          "oracle_private":sd}
        base=variance(sd,N,np.full(len(N),3))
        stats={}
        for k,v in observed.items():
            alloc=allocate(v,N,BUDGET);var=variance(sd,N,alloc)
            stats[k]={"allocation":alloc.tolist(),"oracle_evaluated_exact_design_variance":var,"gain_vs_uniform":1-var/base if base else None}
        oracle=stats["oracle_private"]["gain_vs_uniform"]
        result[quantity]={"stats":stats,"best_nonoracle":max((k for k in stats if k!="oracle_private"),key=lambda k:stats[k]["gain_vs_uniform"]),
          "oracle_gain_minimum_two":oracle,"oracle_gate_15pct":oracle>=.15,"transfer_training_species_counts":train_counts}
    OUT.mkdir(mode=0o700)
    out={"scope":"EXPOSED_FINITE_POPULATION_DEVELOPMENT_ONLY","script_sha256":sha(Path(__file__)),"preflight_sha256":PIN,
     "species":species,"budget":60,"min_labels_per_stratum":2,"target":"crop-weighted reference mean; stratified difference estimator",
     "results":result,"notes":["No confidence intervals evaluated, exact design variances only. Oracle sees all residuals and is not deployable.",
     "Transfer uses other species labels, not a label-free comparator. LLM prior not yet evaluated.",
     "No proof of generalisation or agent novelty."],"validation_payload_reads":0,"gpu_calls":0,"provider_calls":0}
    write(OUT/"receipt.json",out);print(json.dumps(out,indent=2));print("ACQUISITION_BASELINE_SHA256="+sha(OUT/"receipt.json"));print("ACQUISITION_BASELINE_COMPLETE=true")
if __name__=="__main__":main()
