"""Round 2 step-0 screens. Internal AI-assisted research, not causal evidence.
Read sealed C1 development export and original ReLeaf calibration score;
CanolaTrack official training GT cache only, pinned filename metadata.
No RGB payload, validation/evaluation payload, GPU, inference or provider calls.
"""
from pathlib import Path
from collections import defaultdict,Counter
import csv,hashlib,json,math,os,re,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
BASE=ROOT/"data/_staging/external_source_metadata_v0.1"
C1=ROOT/"data/_staging/c1_dev_v0.1"
OUT=ROOT/"data/_staging/phenoguard_round2_preflight_v0.1"
PINS={
 C1/"receipt.json":"68e5a66bfb9807c2056fcd9f7fd8181d35bc287fd6b3b3b121c1b35f30aeca1d",
 BASE/"releaf_calibration_benchmark_v0.1/measurement_score.json":"fb81dc0ba441521a9e683b98c6582573fd1aeb185f2d09d08019b04f6c8db953",
 BASE/"canolatrack_train_feasibility_v0.1/receipt.json":"326cceb23372a4d8e260979f378ae9555b82d704cee55432a0c1bbcc6d5b3461",
 BASE/"canolatrack_joint_contrast_dev_v0.2/receipt.json":"fd3b695c45458195e5e806201824997ac6491f8590fdb27a8228c3c48b7fd9dd"}
REV="fbd27d90d23e0a7fa562f7af5b6f54af1976dd08"
REPO="shl-shawn/CanolaTrack"
CONFIG={"frozen":True,"scope":"EXPOSED_DEVELOPMENT_ONLY",
 "class1":{"min_session_icc":.20,"min_sign_flip":.05,"min_species_adjusted_session_component_ratio":.10,
 "min_crops_per_session_pair":2,"informative_reference_difference":{"count":1.,"projected_union_image_fraction":.01}},
 "class2":{"min_oracle_gain":.15,"weights":"empirical species crop proportions","finite_population_budgets":[40,60]},
 "class3":{"min_track_span_gap_fraction":.20,"min_undecided_fraction":.20,"thresholds":[3,5,7,10,15,20]},
 "notes":["Session error association is not causal acquisition bias. Species-adjusted session component is a descriptive moment estimate relative to total sample variance; not a causal decomposition.",
 "Sign flips require strictly opposite signs; predicted ties tracked separately. Informative differences are exploratory computational thresholds, not biological tolerances.",
 "Class 2 finite population crop sampling, no independence/generalisation assumption for its oracle arithmetic; known residuals used only for oracle.",
 "Class 3 track-span proxy is not biological presence, and final visible count is not a general upper bound. Monotone proxy bounds checked for violations; no annotation semantics clearance."]}
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read(p,h):
    need(sha(p)==h,"hash drift: "+str(p));return json.loads(p.read_text())
def dump(p,x):
    with p.open("x") as f:json.dump(x,f,indent=2,allow_nan=False);f.write("\n")
def mat(keys):
    u=sorted(set(keys));return np.array([[float(k==j) for j in u] for k in keys])
def projector(z):
    return z@np.linalg.pinv(z)
def moments(e,groups,species):
    n=len(e);I=np.eye(n);M=I-np.ones((n,n))/n
    S=mat(groups);P=mat(species);ps=projector(S);pp=projector(P);pb=projector(np.c_[P,S])
    K=S@S.T;df=len(set(groups))-1;dw=n-len(set(groups))
    need(df>0 and dw>0,"session ICC not estimable")
    v=float(e@M@e/(n-1));w=float(e@(I-ps)@e/dw)
    c=float(np.trace((ps-np.ones((n,n))/n)@K))
    raw=float((e@(ps-np.ones((n,n))/n)@e-df*w)/c) if c>1e-9 else None
    ss=max(0,raw) if raw is not None else None
    icc=ss/(ss+w) if ss is not None and ss+w>0 else None
    # Fixed species effect, session random-intercept moment estimator.
    # Q and W are orthogonal projectors for added session indicators
    # and residuals of the combined model, even for crossed species/session.
    Q=pb-pp;W=I-pb;dq=round(float(np.trace(Q)));dr=round(float(np.trace(W)))
    cw=float(np.trace(Q@K))
    aw=float(e@W@e/dr) if dr>0 else None
    ar=float((e@Q@e-dq*aw)/cw) if aw is not None and dq>0 and cw>1e-9 else None
    frac=max(0,ar)/v if ar is not None and v>0 else None
    return {"total_sample_variance":v,"session_icc":icc,"session_variance_raw":raw,"within_session_variance":w,
      "species_adjusted_session_variance_raw":ar,"species_adjusted_within_variance":aw,
      "species_adjusted_session_component_ratio":frac,"species_adjusted_session_df":dq,"residual_df":dr,
      "sessions_with_multiple_species":sum(len({p for p,g0 in zip(species,groups) if g0==g})>1 for g in set(groups))}
def pairs(y,p,groups,species,threshold):
    rows=[]
    for g in sorted(set(groups)):
        ix=np.flatnonzero(np.array(groups)==g)
        if len(ix)<2:continue
        rows.append((g,float(y[ix].mean()),float(p[ix].mean()),set(np.array(species)[ix])))
    result={}
    for key in ("all","same_species_only"):
        n=flip=tie=0;ds=[]
        for i,a in enumerate(rows):
            for b in rows[i+1:]:
                if key=="same_species_only" and not (len(a[3])==len(b[3])==1 and a[3]==b[3]):continue
                dy=a[1]-b[1];dp=a[2]-b[2]
                if abs(dy)<threshold-1e-12:continue
                n+=1;flip+=int(dy*dp<0);tie+=int(dp==0);ds.append(dp-dy)
        result[key]={"informative_pairs":n,"strict_sign_flips":flip,"prediction_ties":tie,
          "sign_flip_rate":flip/n if n else None,"contrast_error_rmse":float(np.sqrt(np.mean(np.square(ds)))) if ds else None}
    return {"eligible_sessions":len(rows),"threshold":threshold,**result}
def allocation(e,species):
    # Finite population, each species stratum with equal cost per crop.
    vals=[e[np.array(species)==s] for s in sorted(set(species))]
    N=np.array([len(v) for v in vals]);need((N>=2).all(),"singleton species stratum")
    W=N/N.sum();sig=np.array([v.std(ddof=1) for v in vals])
    denom=float(W@(sig**2));gain=1-float(W@sig)**2/denom if denom>0 else 0.
    def variance(k):return float(np.sum(W**2*sig**2*(1/k-1/N)))
    def alloc(budget,oracle):
        k=np.ones(len(N),int)
        need(len(N)<=budget<=N.sum(),"budget")
        for _ in range(budget-len(N)):
            if oracle:priority=W**2*sig**2/(k*(k+1))
            else:priority=N*budget/N.sum()-k
            priority=np.where(k<N,priority,-np.inf)
            k[np.argmax(priority)]+=1
        return k
    budgets=[]
    for b in CONFIG["class2"]["finite_population_budgets"]:
        if len(N)<=b<=N.sum():
            a=alloc(b,False);o=alloc(b,True);v0,v1=variance(a),variance(o)
            budgets.append({"budget":b,"proportional_variance":v0,"integer_oracle_variance":v1,
                "oracle_gain_vs_proportional":1-v1/v0 if v0>0 else None,"proportional_n":a.tolist(),"oracle_n":o.tolist()})
    return {"species":sorted(set(species)),"population_counts":N.tolist(),"residual_sd":sig.tolist(),
      "weighted_oracle_gain":gain,"finite_population_budget_comparisons":budgets,"gate_pass":gain>=.15}
def releaf():
    c=read(C1/"receipt.json",PINS[C1/"receipt.json"])
    need(c["scope"]=="C1_DESCRIPTIVE_DEVELOPMENT_ONLY" and c["validation_payload_reads"]==0,"C1 scope")
    f=C1/"releaf/units.csv";need(sha(f)==c["files"]["releaf/units.csv"],"C1 export drift")
    p=BASE/"releaf_calibration_benchmark_v0.1/measurement_score.json";s=read(p,PINS[p])
    need(s["scope"]=="CALIBRATION_ONLY_PUBLISHED_REFERENCE_AGREEMENT" and s["registered"]==s["scoreable"]==100 and not s["evaluation_access"],"ReLeaf scope")
    by={r["id"]:r for r in s["rows"]};need(len(by)==100,"ReLeaf unique IDs")
    rows=defaultdict(dict)
    with f.open(newline="") as fp:
        for r in csv.DictReader(fp):
            i=r["unit_id"];q=r["quantity"]
            need(r["source"]=="releaf" and i in by and r["group_id"]==by[i]["group"] and q in CONFIG["class1"]["informative_reference_difference"] and q not in rows[i],"export row")
            rows[i][q]=[float(r["reference"]),float(r["prediction"])]
    need(set(rows)==set(by) and all(len(r)==2 for r in rows.values()),"export completeness")
    ids=sorted(by);g=[by[i]["group"] for i in ids];sp=[str(by[i]["species"]) for i in ids]
    need(len(set(g))==60 and len(set(sp))==20,"ReLeaf group/species drift")
    res={}
    for q,th in CONFIG["class1"]["informative_reference_difference"].items():
        y,p=np.array([rows[i][q] for i in ids]).T
        need(np.isfinite(y).all() and np.isfinite(p).all(),"nonfinite data")
        if q=="count":need(np.array_equal(y,np.array([by[i]["reference_count"] for i in ids])),"count reference drift")
        e=p-y;m=moments(e,g,sp);v=pairs(y,p,g,sp,th)
        criteria={"icc":m["session_icc"] is not None and m["session_icc"]>=.2,
          "sign_flip":v["all"]["sign_flip_rate"] is not None and v["all"]["sign_flip_rate"]>=.05,
          "species_adjusted_session_component":m["species_adjusted_session_component_ratio"] is not None and m["species_adjusted_session_component_ratio"]>=.1}
        rmse=v["all"]["contrast_error_rmse"];w=m["within_session_variance"]
        # Sensitivity arithmetic only: neglect transport-estimator sampling
        # variance and finite-population corrections, as in Opus formula.
        kstar={str(a):2*w/((1-a)**2*rmse**2) if rmse is not None and rmse>0 else None for a in (.3,.5,.7)}
        res[q]={"class1":{"moments":m,"pairs":v,"criteria":criteria,"gate_pass":all(criteria.values()),"hypothetical_k_star":kstar},
                "class2":allocation(e,sp)}
    return {"registered_crops":100,"sessions":60,"species":20,"quantities":res}
def span_metrics(frames,tracks):
    first={i:min(v) for i,v in tracks.items()};last={i:max(v) for i,v in tracks.items()}
    visible=[sum(f in v for v in tracks.values()) for f in frames]
    span=[sum(first[i]<=f<=last[i] for i in tracks) for f in frames]
    need(all(a<=b for a,b in zip(visible,span)),"track span invariant")
    # No annotation row means unknown visibility, not verified zero.
    known=np.array(visible)>0;v=np.array(visible);s=np.array(span)
    low=np.maximum.accumulate(v);upper=v[-1]
    undecided=invalid=claims=0
    for j in range(len(frames)):
        if not known[j] or not known[-1]:continue
        for k in CONFIG["class3"]["thresholds"]:
            claims+=1
            if low[j]>s[j] or upper<s[j] or low[j]>upper:invalid+=1
            elif low[j]<k<=upper:undecided+=1
    return {"registered_frames":len(frames),"annotated_frames":int(known.sum()),"gap_frames":int(((s-v)>=1)[known].sum()),
      "gap_frames_if_zero_rows_assumed_empty":int(((s-v)>=1).sum()),"monotonicity_violation":bool((np.diff(s)<0).any()),
      "claims":claims,"undecided_claims":undecided,"invalid_bound_claims":invalid}
def canola():
    from huggingface_hub import HfApi,hf_hub_download
    t=read(BASE/"canolatrack_train_feasibility_v0.1/receipt.json",PINS[BASE/"canolatrack_train_feasibility_v0.1/receipt.json"])
    j=read(BASE/"canolatrack_joint_contrast_dev_v0.2/receipt.json",PINS[BASE/"canolatrack_joint_contrast_dev_v0.2/receipt.json"])
    need(t["revision"]==j["revision"]==REV and t["validation_file_downloads"]==j["validation_reads"]==0,"Canola scope")
    gt={}
    for p in t["source_hashes"]:
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/gt/gt\.txt",p)
        if m:gt[m[1]]=p
        else:need(p=="proposals/det_db_train.json","unexpected source")
    need(len(gt)==147 and set(gt)==set(j["rows"]),"training inventory")
    files=HfApi(token=False).list_repo_files(REPO,repo_type="dataset",revision=REV,token=False)
    frames=defaultdict(set)
    for p in files:
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/img/(\d+)\.(?:jpg|jpeg|png)",p,re.I)
        if m:frames[m[1]].add(int(m[2]))
    need(set(frames)==set(gt) and all(len(frames[i])==j["rows"][i]["registered_frame_count"] for i in gt),"frame metadata drift")
    totals=Counter()
    for i,p in sorted(gt.items()):
        f=Path(hf_hub_download(REPO,p,repo_type="dataset",revision=REV,local_files_only=True,token=False))
        need(sha(f)==t["source_hashes"][p],"cached GT drift")
        tracks=defaultdict(set)
        with f.open(newline="") as fp:
            for z in csv.reader(fp):
                if not z:continue
                need(len(z)>=6,"annotation schema")
                a,b=int(z[0]),int(z[1]);need(a in frames[i] and a not in tracks[b],"track inventory")
                tracks[b].add(a)
        totals.update(span_metrics(sorted(frames[i]),tracks))
    d=dict(totals);d["registered_plants"]=147
    d["gap_fraction_annotated"]=d["gap_frames"]/d["annotated_frames"]
    d["gap_fraction_registered"]=d["gap_frames"]/d["registered_frames"]
    d["undecided_fraction"]=d["undecided_claims"]/d["claims"] if d["claims"] else None
    d["invalid_bound_fraction"]=d["invalid_bound_claims"]/d["claims"] if d["claims"] else None
    d["proxy_gate_pass"]=d["gap_fraction_registered"]>=.2 and d["undecided_fraction"] is not None and d["undecided_fraction"]>=.2
    d["decision"]="PROXY_GATE_FAIL" if not d["proxy_gate_pass"] else "BLOCKED_BOUND_ASSUMPTIONS" if d["invalid_bound_claims"] or d["monotonicity_violation"] else "PROXY_GATE_PASS_SEMANTICS_UNRESOLVED"
    return d
def selftest():
    e=np.array([-3.,-3.,3.,3.,-3.,-3.,3.,3.])
    m=moments(e,list("aabbccdd"),list("ssssTTTT"))
    need(m["session_icc"]>.9 and m["species_adjusted_session_component_ratio"]>.1,"positive session test")
    z=np.array([-1.,1.,-1.,1.,-1.,1.,-1.,1.])
    m=moments(z,list("aabbccdd"),list("ssssTTTT"))
    need(m["session_icc"]==0 and m["species_adjusted_session_component_ratio"]==0,"null session test")
    need(not allocation(np.array([-1.,1.,-1.,1.]),["a","a","b","b"])["gate_pass"],"null allocation")
    need(allocation(np.array([0.,0.,-4.,4.]),["a","a","b","b"])["gate_pass"],"heterogeneous allocation")
    s=span_metrics([1,2,3],{1:{1,3},2:{1,2,3}})
    need(s["gap_frames"]==1 and s["invalid_bound_claims"]==0,"span proxy test")
    print("ROUND2_SELFTEST_PASS=true")
def main():
    os.umask(0o077);selftest()
    if sys.argv[1:]==["--self-test"]:return
    need(not sys.argv[1:] and not OUT.exists(),"arguments or prior output")
    need(not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY")),"credential guard")
    for p,h in PINS.items():need(sha(p)==h,"source drift")
    r=releaf()
    print("ROUND2_RELEAF="+json.dumps(r,allow_nan=False),flush=True)
    c=canola()
    result={"scope":CONFIG["scope"],"config":CONFIG,"releaf":r,"canola_track_span_proxy":c,
      "script_sha256":sha(Path(__file__)),"input_sha256":{str(p.relative_to(ROOT)):h for p,h in PINS.items()},
      "validation_payload_reads":0,"rgb_reads":0,"new_data_downloads":0,"gpu_calls":0,"provider_calls":0}
    OUT.mkdir(mode=0o700);dump(OUT/"receipt.json",result)
    print(json.dumps(result,indent=2,allow_nan=False))
    print("ROUND2_RECEIPT_SHA256="+sha(OUT/"receipt.json"))
    print("ROUND2_PREFLIGHT_COMPLETE=true")
if __name__=="__main__":main()
