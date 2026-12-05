"""Internal AI-assisted development falsification, not an approved test.
Use only locally cached, hash-pinned official TRAIN annotation/proposals.
No validation payload reads, data downloads, images, model calls, or refitting closed tests.
Repository filename metadata is queried at the pinned revision; training data
payloads are loaded exclusively from the existing cache.
Compare joint residual sets for all temporal count contrasts; graph closure
is standard difference-constraint inference, not asserted novel.
"""
from pathlib import Path
from collections import defaultdict
import hashlib,json,math,os,re,csv,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_canolatrack_train_feasibility_v01 as dev
PIN="326cceb23372a4d8e260979f378ae9555b82d704cee55432a0c1bbcc6d5b3461"
DEV_SHA="8cd91ae0bb2c57bcc136c36c6979fc57db6c125ed036d9dd2c75402c7ea5fc56"
REV="fbd27d90d23e0a7fa562f7af5b6f54af1976dd08"
OUT=dev.OUT.parent/"canolatrack_joint_contrast_dev_v0.2"
PROPOSAL="proposals/det_db_train.json"
N=31
need,sha,dump=dev.need,dev.sha,dev.dump
def close(w):
    d=w.copy()
    for k in range(len(d)):d=np.minimum(d,d[:,k,None]+d[None,k,:])
    return d
def differences(e):
    # anchor residual is exactly zero, then N observation residuals.
    a=np.concatenate([np.zeros((len(e),1)),e],axis=1)
    return abs(a[:,:,None]-a[:,None,:])
def conformal(x):
    return dev.conformal(x)
def calibrate(fit,cal):
    need(fit.shape[1]==cal.shape[1]==N and len(fit)>=10 and len(cal)>=10,"insufficient complete fit/calibration trajectories")
    # All policy shape estimates use only fit plants; common alpha=.1.
    df,dc=differences(fit),differences(cal)
    iu=np.triu_indices(N+1,1)
    s=np.maximum(1,np.quantile(df,.8,axis=0,method="higher"))
    np.fill_diagonal(s,0)
    q=conformal(np.max(dc[:,iu[0],iu[1]]/s[iu],axis=1))
    direct=q*s
    closed=close(direct)
    need(np.all(closed<=direct+1e-10) and np.allclose(closed,closed.T),"closure invariants")
    # Endpoint simultaneous rectangular region, with same training
    # scale estimator and one joint calibration score per plant.
    se=s[0,1:]
    qe=conformal(np.max(abs(cal)/se,axis=1));z=np.r_[0.,qe*se]
    endpoint=z[:,None]+z[None,:];np.fill_diagonal(endpoint,0)
    # Unscaled all-contrast joint calibration.
    qu=conformal(np.max(dc[:,iu[0],iu[1]],axis=1))
    uniform=np.full((N+1,N+1),qu);np.fill_diagonal(uniform,0)
    # Covariance-aware ellipsoid: regularized uncentered second moment.
    # Its support function gives exact contrast radii.
    cov=(fit.T@fit)/len(fit)
    cov=.75*cov+.25*np.diag(np.diag(cov))+.25*np.eye(N)
    inv=np.linalg.inv(cov)
    qell=conformal(np.sqrt(np.maximum(0,np.einsum("ni,ij,nj->n",cal,inv,cal))))
    aug=np.zeros((N+1,N+1));aug[1:,1:]=cov
    ell=qell*np.sqrt(np.maximum(0,np.diag(aug)[:,None]+np.diag(aug)[None,:]-2*aug))
    radii={"joint_endpoint":endpoint,"joint_uniform_contrasts":uniform,"joint_scaled_contrasts":direct,
           "joint_covariance_ellipsoid":ell,"graph_closed_scaled":closed}
    # Ordinary marginal per-contrast split conformal, deliberately not
    # simultaneous. Same calibration trajectories and no fitting.
    marginal=np.zeros((N+1,N+1))
    for i,j in zip(*iu):marginal[i,j]=marginal[j,i]=conformal(dc[:,i,j])
    radii["marginal_each_contrast"]=marginal
    return radii
def selftest():
    d=np.array([[0.,2.,9.],[2.,0.,3.],[9.,3.,0.]])
    need(close(d)[0,2]==5 and np.array_equal(close(close(d)),close(d)),"closure selftest")
    e=np.zeros((1,N));e[0,:3]=[2.,-1.,4.]
    z=differences(e)
    need(z[0,0,1]==2 and z[0,1,2]==3 and z[0,2,3]==5,"anchor and difference test")
    # Constructed calibration example checks all feasible residuals
    # remain covered after closure, not an empirical research result.
    rng=np.random.default_rng(13);fit=rng.integers(-3,4,(40,N));cal=rng.integers(-3,4,(30,N))
    r=calibrate(fit,cal);d=differences(cal);before=(d<=r["joint_scaled_contrasts"]+1e-10).all((1,2))
    after=(d<=r["graph_closed_scaled"]+1e-10).all((1,2))
    need(np.array_equal(before,after),"joint coverage preserved by closure")
    print("JOINT_CONTRAST_SELFTEST_PASS=true")
def registered_grid(frames,n):
    # Nearest equally spaced observation ranks, with exact endpoints.
    # Uses filenames only, not GT, predictions, or their availability.
    need(len(frames)>=n>=2 and frames==sorted(set(frames)),"invalid registered grid")
    ix=[(2*j*(len(frames)-1)+(n-1))//(2*(n-1)) for j in range(n)]
    need(len(set(ix))==n and ix[0]==0 and ix[-1]==len(frames)-1,"grid rank collision")
    return [frames[j] for j in ix]
def load():
    global N
    from huggingface_hub import hf_hub_download,HfApi
    need(sha(Path(dev.__file__))==DEV_SHA,"train code drift")
    f=dev.OUT/"receipt.json";need(sha(f)==PIN,"train receipt drift")
    t=json.loads(f.read_text())
    need(t["revision"]==REV and t["validation_file_downloads"]==0 and t["train_plants"]==147,"train scope")
    by={r["plant"]:r for r in t["rows"]}
    gt={}
    for p in t["source_hashes"]:
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/gt/gt\.txt",p)
        if m:gt[m[1]]=p
        else:need(p==PROPOSAL,"unexpected source member")
    need(set(gt)==set(by) and len(by)==147 and PROPOSAL in t["source_hashes"],"train source inventory")
    def get(p):
        need(p in t["source_hashes"] and (p==PROPOSAL or p in gt.values()),"train allowlist")
        f=Path(hf_hub_download(dev.REPO,p,repo_type="dataset",revision=REV,local_files_only=True,token=False))
        need(sha(f)==t["source_hashes"][p],"cached source drift")
        return f
    # Freeze grid using only the immutable registered image filenames.
    # No reads of validation payloads or image contents.
    files=HfApi(token=False).list_repo_files(dev.REPO,repo_type="dataset",revision=REV,token=False)
    frames=defaultdict(set)
    for p in files:
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/img/(\d+)\.(?:jpg|jpeg|png)",p,re.I)
        if m:frames[m[1]].add(int(m[2]))
    need(set(frames)==set(by),"registered train image inventory drift")
    for i in by:
        need([min(frames[i]),max(frames[i])]==by[i]["frames"],"registered endpoints drift")
    N=min(31,min(map(len,frames.values())))
    need(N>=7,"insufficient registered observations for joint contrast study")
    grids={i:registered_grid(sorted(frames[i]),N) for i in by}
    print("REGISTERED_FRAME_COUNT_HISTOGRAM="+json.dumps({n:sum(len(f)==n for f in frames.values()) for n in sorted(set(map(len,frames.values())))}),flush=True)
    print("REGISTERED_GRID_POINTS="+str(N),flush=True)
    pred=defaultdict(dict)
    for k,lines in json.loads(get(PROPOSAL).read_text()).items():
        m=re.fullmatch(r"(?:CanolaTrack/)?train/([^/]+)/(\d+)\.txt",k)
        need(m and m[1] in by and isinstance(lines,list),"proposal structure")
        i,j=m[1],int(m[2]);need(j in frames[i] and j not in pred[i],"proposal outside registered inventory or duplicate")
        for line in lines:
            z=[float(v) for v in line.split(",")]
            need(len(z)==5 and math.isfinite(z[4]) and 0<=z[4]<=1,"proposal row")
            dev.box(*z[:4])
        pred[i][j]=len(lines)
    rows={}
    for i,p in sorted(gt.items()):
        first,last=by[i]["frames"]
        days=grids[i]
        g=defaultdict(int);ids=set()
        with get(p).open(newline="") as f:
            for z in csv.reader(f):
                if not z:continue
                need(len(z)>=6,"GT row")
                j,k=int(z[0]),int(z[1]);need(j in frames[i] and (j,k) not in ids,"GT inventory")
                ids.add((j,k));dev.box(*map(float,z[2:6]));g[j]+=1
        if by[i]["state"]=="SCOREABLE":
            need([g[first],g[last]]==[int(v[0]) for v in by[i]["reference"]] and [pred[i][first],pred[i][last]]==[int(v[0]) for v in by[i]["prediction"]],"endpoint replay")
        # Conservative: absent GT row or absent proposal entry is unknown,
        # not zero, consistent with original frozen evaluation.
        missing=[j for j in days if j not in g or j not in pred[i]]
        rows[i]={"registered_frame_count":len(frames[i]),"selected_frames":days,"missing_frames":missing,"residual":None if missing else [pred[i][j]-g[j] for j in days]}
    # Reuse original 100/47 split, then deterministic 50/50 subdivision
    # within original calibration IDs. No replacement of missing plants.
    orig=t["split"]["calibration"];check=t["split"]["development_check"]
    need(len(orig)==100 and len(check)==47 and len(set(orig+check))==147 and set(orig+check)==set(rows),"split integrity")
    ranked=sorted(orig,key=lambda x:hashlib.sha256(("joint-contrast-20261203:"+x).encode()).hexdigest())
    return rows,{"fit":ranked[:50],"calibration":ranked[50:],"development_check":check}
def main():
    os.umask(0o077);selftest()
    need(registered_grid([1,3,9,12,20],3)==[1,9,20],"irregular grid test")
    need(not OUT.exists(),"preserve previous run")
    need(not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY")),"credential guard")
    rows,split=load()
    def array(k):
        vals=[rows[i]["residual"] for i in split[k] if rows[i]["residual"] is not None]
        return np.asarray(vals,float).reshape(-1,N)
    fit,cal,test=[array(k) for k in ("fit","calibration","development_check")]
    inventory={k:{"registered":len(v),"complete":sum(rows[i]["residual"] is not None for i in v)} for k,v in split.items()}
    print("TRAJECTORY_INVENTORY="+json.dumps(inventory),flush=True)
    result={"scope":"EXPOSED_OFFICIAL_TRAIN_DEVELOPMENT_ONLY","script_sha256":sha(Path(__file__)),
      "training_receipt_sha256":PIN,"revision":REV,"inventory":inventory,"split":split,"rows":rows,
      "grid_points":N,"contrasts_per_plant":N*(N-1)//2,"endpoint_queries_per_plant":N,"grid_rule":"min(31, minimum registered train frame count); nearest equally spaced observation ranks, endpoints fixed", "metadata_listing_only":True,"alpha":.1,"criteria":{"min_registered_joint_coverage":.9,"min_width_reduction_vs_best_eligible_joint_baseline":.10},
      "validation_reads":0,"new_downloads":0,"rgb_reads":0,"gpu_calls":0,"provider_calls":0,
      "limitations":["Official training proposals may be in-sample; previous endpoint outcomes exposed.",
       "Joint event covers every endpoint and pairwise difference on the registered rank grid, not all original frames or equal calendar-time lags.",
       "Missing GT rows not inferred as zero. Complete-case fit/calibration; missing check plants count against registered coverage.",
       "Coverage theorem conditional on exchangeable complete plant trajectories and fixed fit; not established for this data.",
       "Graph closure and conformal scores are established techniques; no novelty or agent efficacy established."]}
    if len(fit)<10 or len(cal)<10 or not len(test):
        result.update(status="INSUFFICIENT_COMPLETE_TRAJECTORIES",gate_pass=False)
    else:
        r=calibrate(fit,cal);d=differences(test);iu=np.triu_indices(N,1);ix=(iu[0]+1,iu[1]+1)
        stats={}
        for k,w in r.items():
            good=d<=w+1e-10
            n=int(good.all((1,2)).sum())
            # Average widths for all grid contrasts, not endpoints.
            stats[k]={"joint_covered":n,"scoreable":len(test),"registered":47,
                "joint_coverage_scoreable":n/len(test),"joint_coverage_registered":n/47,
                "mean_pairwise_marginal_coverage_scoreable":float(good[:,ix[0],ix[1]].mean()),
                "mean_contrast_width":float(2*w[ix].mean()),"max_contrast_width":float(2*w[ix].max()),
                "mean_endpoint_width":float(2*w[0,1:].mean())}
        need(np.array_equal((d<=r["joint_scaled_contrasts"]+1e-10).all((1,2)),(d<=r["graph_closed_scaled"]+1e-10).all((1,2))),"joint coverage not preserved plant by plant")
        eligible=[k for k in ("joint_endpoint","joint_uniform_contrasts","joint_scaled_contrasts","joint_covariance_ellipsoid") if stats[k]["joint_coverage_registered"]>=.9]
        best=min(eligible,key=lambda k:stats[k]["mean_contrast_width"]) if eligible else None
        w=stats["graph_closed_scaled"]["mean_contrast_width"];b=stats[best]["mean_contrast_width"] if best else None
        reduction=1-w/b if b is not None and b>0 else None
        gate=stats["graph_closed_scaled"]["joint_coverage_registered"]>=.9 and reduction is not None and reduction>=.10
        result.update(status="DEVELOPMENT_COMPLETE",results=stats,best_eligible_joint_baseline=best,width_reduction=reduction,
          graph_edges_tightened=int((r["graph_closed_scaled"][ix]<r["joint_scaled_contrasts"][ix]-1e-10).sum()),gate_pass=gate,
          radii={k:v.tolist() for k,v in r.items()})
    OUT.mkdir(mode=0o700);dump(OUT/"receipt.json",result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("rows","split","radii")},indent=2))
    print("JOINT_CONTRAST_DEV_SHA256="+sha(OUT/"receipt.json"))
    print("JOINT_CONTRAST_DEV_COMPLETE=true")
if __name__=="__main__":main()
