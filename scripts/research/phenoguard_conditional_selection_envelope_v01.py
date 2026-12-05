"""Exact integer conditional selection envelope. Secondary analysis 3cc44da.
Requires frozen cohort and independently verified reference receipt. No model data."""
import bisect,hashlib,json,math,sys
from pathlib import Path
from fractions import Fraction

COHORT="5289974f3622a348b3626aca66993fd8a820369f6deb4f5a0950bee2173396f2"
REFERENCE="0c5a7b8a1c5e9f7432dbaf683629536dd3177fecc218ddc088341b93b8fc1e24"
def need(c,m):
    if not c: raise RuntimeError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def envelope(a,n,c,m):
    t=a+c;lo=max(0,t-m);hi=min(n,t)
    w=[math.comb(n,lo)*math.comb(m,t-lo)]
    for k in range(lo,hi):
        q,r=divmod(w[-1]*(n-k)*(t-k),(k+1)*(m-t+k+1))
        need(r==0,"nonintegral recurrence");w.append(q)
    W=sum(w);need(W==math.comb(n+m,t),"Vandermonde")
    d={};s=0
    for x in sorted(w):s+=x;d[x]=s
    f=[d[x] for x in w];central=[];s=0
    for x in w:
        s+=x;central.append(min(W,2*min(s,W-s+x)))
    minimum=[min(x,y) for x,y in zip(f,central)]
    values=[];cums=[];s=0
    for p,x in sorted(zip(minimum,w)):
        s+=x
        if values and values[-1]==p:cums[-1]=s
        else:values.append(p);cums.append(s)
    def adjusted(p):
        i=bisect.bisect_right(values,p);return max(p,cums[i-1] if i else 0)
    rf=[20*p<=W for p in f];rc=[20*p<=W for p in central]
    ru=[20*p<=W for p in minimum];ra=[20*adjusted(p)<=W for p in minimum]
    rb=[40*p<=W for p in minimum]
    sums=[sum(x for x,b in zip(w,r) if b) for r in (rf,rc,ru,ra,rb)]
    sf,sc,su,sa,sb=sums
    need(20*sf<=W and 20*sc<=W and 20*sa<=W and sb<=sa<=su,"size invariant")
    # q_j is superuniform; check all distinct attained adjusted minimum values
    pvalues=sorted(zip([adjusted(p) for p in minimum],w));cum=0
    for p,x in pvalues:
        cum+=x;need(cum<=p,"adjusted CDF invariant")
    i=a-lo
    return {"support":len(w),"F":float(Fraction(f[i],W)),"C":float(Fraction(central[i],W)),
        "qF":float(Fraction(adjusted(f[i]),W)),"qC":float(Fraction(adjusted(central[i]),W)),
        **{k:float(Fraction(v,W)) for k,v in zip(("sizeF","sizeC","union","adjusted_union","bonferroni_union"),sums)},
        "raw_union_exceeds_alpha":20*su>W,"union_equals_F":su==sf,
        "adjusted_equals_raw":sa==su,"distinct_rejection_regions":rf!=rc,
        "adjusted_improves_bonferroni":sa>sb,
        "observed_F_decision_changed":rf[i] and 20*adjusted(f[i])>W,
        "observed_C_decision_changed":rc[i] and 20*adjusted(central[i])>W}
def main():
    root=Path(sys.argv[1]);cohort=root/"cohort.json";ref=root/"reference.receipt.json"
    need(sha(cohort)==COHORT and sha(ref)==REFERENCE,"frozen inputs differ")
    c=json.loads(cohort.read_bytes());r=json.loads(ref.read_bytes());rr={x["task_id"]:x for x in r["rows"]}
    need(len(rr)==len(c["rows"])==73,"cohort coverage")
    rows=[]
    for t in c["rows"]:
        e=envelope(*(t[k] for k in ("a","n","c","m")))
        need(max(abs(e[k]-rr[t["task_id"]][k]) for k in ("F","C"))<=1e-9,"reference disagreement "+t["task_id"])
        rows.append({"task_id":t["task_id"],"group":t["group"],**e})
    summary={"scope":"SECONDARY_EXACT_CONDITIONAL_ENVELOPE_OBSERVED_MARGINS",
        "cohort_sha256":COHORT,"reference_sha256":REFERENCE,"runner_sha256":sha(Path(__file__)),
        "cases":len(rows),"support_points":sum(x["support"] for x in rows),
        "raw_union_exceeds_alpha":sum(x["raw_union_exceeds_alpha"] for x in rows),
        "max_raw_union":max(x["union"] for x in rows),"max_adjusted_union":max(x["adjusted_union"] for x in rows),
        "distinct_rejection_regions":sum(x["distinct_rejection_regions"] for x in rows),
        "union_equals_F":sum(x["union_equals_F"] for x in rows),
        "adjusted_equals_raw":sum(x["adjusted_equals_raw"] for x in rows),
        "adjusted_improves_bonferroni":sum(x["adjusted_improves_bonferroni"] for x in rows),
        "observed_decision_changes":sum(x["observed_F_decision_changed"] or x["observed_C_decision_changed"] for x in rows),
        "mean_sizes":{k:sum(x[k] for x in rows)/len(rows) for k in ("sizeF","sizeC","union","adjusted_union","bonferroni_union")},
        "model_outputs_accessed":0,"model_calls":0,"rows":rows}
    b=(json.dumps(summary,indent=2,allow_nan=False)+"\n").encode()
    p=root/"conditional_envelope.receipt.json"
    if p.exists():need(p.read_bytes()==b,"existing receipt differs")
    else:
        with p.open("xb") as f:f.write(b)
    print(json.dumps({k:v for k,v in summary.items() if k!="rows"},indent=2))
    print("ENVELOPE_SHA256="+sha(p))
if __name__=="__main__":main()
