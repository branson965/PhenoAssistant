"""Conventional active observation acquisition feasibility, not a novel method.
Each outer fold: 33 vision-training plants, 11 policy-fitting plants, 11
evaluation plants. Fixed source and development cohort; no fresh confirmation.
Query-specific versus query-blind fitted value policies; same evidence,
terminal estimator, costs and training plants. No actual agent or hardware cost.
"""
from pathlib import Path
import os,sys,json,itertools
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_sorghum_multiview_dev_v01 as base
OUT=base.ST/"phenoguard_sorghum_decision_dev_v0.1"
STAGE="a4d265d9d74ccf9c928ad80383bae4f71b871f14feef704c2943b2dfe62f54e2"
PILOT="402d800bb6d8ac5c9269049aa4efc070b69060d6129612ca5690addebbdb7141"
PRED="1cca065f4af8aa967e0aff795a352286e695f8e056ee6b236d08341f414b8c21"
CFG={"scope":"EXPOSED_DEVELOPMENT_ONLY","queries":[5,7,9,11],"query":"published count >= threshold","costs":[.01,.025,.05],"primary_cost":.025,"abstention_loss":.25,"wrong_decision_loss":1.,"correct_decision_loss":0.,"initial_angle":108,"bandwidth_leaves":.75,"primary_min_relative_loss_reduction":.05,"primary_min_mean_views_saved_vs_all":1.,"notes":["Thresholds and costs are artificial decision tasks, not agronomic recommendations.","Acquisition is replay of precomputed outputs; equal unit costs, no physical acquisition or LLM efficacy.","Five outer rotations, policy fitting on one separate fold, no outer evaluation labels in training or policy selection.","Kernel fitted value iteration is an established conventional approach. No novel algorithm claim."]}
need,write,digest,read=base.need,base.write,base.digest,base.read
START=1<<3;FULL=31
MASKS=[m for m in range(1,32) if m&START]
def cols(m):return [i for i in range(5) if m&(1<<i)]
def inputs():
    p=read(base.OUT/"score.json",PILOT);need(p["headroom_gate_pass"] and p["predictions_sha256"]==PRED,"pilot gate")
    need(digest(base.OUT/"predictions.json")==PRED,"pilot prediction drift")
    st=read(base.OUT/"stage.json",STAGE);plan=read(base.OUT/"plan.json",st["plan_sha256"])
    rows,fm=base.inventory()
    need(plan["rows"]==rows and plan["fold_by_plant"]==fm and st["decoded"]==4280 and st["reserved_images_decoded"]==0,"source drift")
    need(digest(base.OUT/"images.npy")==st["images_sha256"],"image array drift")
    return rows,fm
def train():
    import torch
    from torch import nn
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available(),"GPU allocation")
    need(not OUT.exists(),"preserve prior run")
    rows,fm=inputs();OUT.mkdir(mode=0o700)
    x=np.load(base.OUT/"images.npy",allow_pickle=False)
    need(x.shape==(4280,128,128,3) and x.dtype==np.uint8,"array")
    y=np.array([r["count"] for r in rows],np.float32)
    groups=np.array([fm[r["plant"]] for r in rows])
    data=torch.from_numpy(x.transpose(0,3,1,2)).float().div_(255);yt=torch.from_numpy(y)
    torch.backends.cudnn.benchmark=False
    def model():
        layers=[];c=3
        for d in (16,32,64,96):
            layers.extend([nn.Conv2d(c,d,3,padding=1),nn.BatchNorm2d(d),nn.ReLU(),nn.MaxPool2d(2)]);c=d
        return nn.Sequential(*layers,nn.AdaptiveAvgPool2d((4,4)),nn.Flatten(),nn.Linear(96*16,64),nn.ReLU(),nn.Linear(64,1))
    records=[]
    for f in range(5):
        cf=(f+1)%5
        tr=np.flatnonzero((groups!=f)&(groups!=cf));ca=np.flatnonzero(groups==cf);te=np.flatnonzero(groups==f)
        sets=[{rows[i]["plant"] for i in z} for z in (tr,ca,te)]
        need([len(z) for z in sets]==[33,11,11] and not any(sets[i]&sets[j] for i,j in ((0,1),(0,2),(1,2))),"partition")
        seed=base.CFG["seed"]+f;torch.manual_seed(seed);torch.cuda.manual_seed_all(seed);rng=np.random.default_rng(seed)
        net=model().cuda();opt=torch.optim.AdamW(net.parameters(),lr=base.CFG["lr"]);loss_fn=nn.MSELoss()
        mu=float(y[tr].mean());sd=max(1.,float(y[tr].std()))
        for epoch in range(base.CFG["epochs"]):
            net.train()
            for ix in np.array_split(rng.permutation(tr),int(np.ceil(len(tr)/base.CFG["batch"]))):
                opt.zero_grad();loss=loss_fn(net(data[ix].cuda()).flatten(),(yt[ix].cuda()-mu)/sd)
                need(bool(torch.isfinite(loss)),"loss");loss.backward();opt.step()
        net.eval();part={}
        with torch.inference_mode():
            for name,idx in (("policy",ca),("evaluation",te)):
                result=[]
                for ix in np.array_split(idx,int(np.ceil(len(idx)/base.CFG["batch"]))):
                    v=np.maximum(0,net(data[ix].cuda()).flatten().cpu().numpy()*sd+mu)
                    need(np.isfinite(v).all(),"predictions")
                    result.extend({"index":int(i),"prediction":float(z)} for i,z in zip(ix,v))
                part[name]=result
        records.append({"fold":f,"policy_fold":cf,"parts":part})
        print("DECISION_MODEL_FOLD_COMPLETE="+str(f),flush=True)
    write(OUT/"predictions.json",{"config":CFG,"script_sha256":digest(Path(__file__)),"stage_sha256":STAGE,"pilot_sha256":PILOT,"job_id":os.environ["SLURM_JOB_ID"],"torch":torch.__version__,"records":records})
    print("DECISION_PREDICTION_SHA256="+digest(OUT/"predictions.json"))
def kernel(x,z,groups,mask,exclude=False):
    c=cols(mask);delta=(x[:,None,c]-z[None,:,c])
    logw=-np.mean(delta**2,axis=2)/(2*CFG["bandwidth_leaves"]**2)
    # Equal plant weight for the empirical policy-fitting distribution.
    _,inv,n=np.unique(groups,return_inverse=True,return_counts=True)
    logw-=np.log(n[inv])[None,:]
    if exclude:
        need(len(x)==len(z),"leave-plant-out kernel shape")
        logw=np.where(groups[:,None]==groups[None,:],-np.inf,logw)
    logw-=logw.max(1,keepdims=True)
    w=np.exp(logw);need(np.isfinite(w).all() and (w.sum(1)>0).all(),"kernel support")
    return w/w.sum(1,keepdims=True)
def terminal(p):
    # actions: 0 NO, 1 YES, 2 WITHHOLD; choose withholding on ties.
    loss=np.stack([p,1-p,np.full_like(p,CFG["abstention_loss"])],axis=-1)
    action=2-np.argmin(loss[...,::-1],axis=-1)
    return loss.min(-1),action
def actual(action,y):
    return np.where(action==2,CFG["abstention_loss"],action!=y).astype(float)
def fit_policy(W,stop,cost,mode):
    # Standard fitted backward value iteration on policy-fitting examples.
    # For greedy policy only immediate successor stopping values are used.
    value={};action_values={}
    for m in sorted(MASKS,key=lambda m:(-m.bit_count(),m)):
        candidates=[stop[m]]
        for j in range(5):
            if not m&(1<<j):
                child=m|(1<<j)
                candidates.append(cost+W[m]@(stop[child] if mode=="myopic" else value[child]))
        a=np.stack(candidates,axis=1);action_values[m]=a;value[m]=a.min(1)
    return value
def rollout(W,stop,actions,cal_stop,cal_values,cost,mode,qblind=False):
    n,q=actions[START].shape
    outputs=np.empty((n,q),int);views=np.empty((n,q),int);masks=np.empty((n,q),int)
    for i in range(n):
        for k in range(q):
            m=START
            while True:
                s=stop[m][i];choices=[float(s.mean() if qblind else s[k])];js=[-1]
                for j in range(5):
                    if not m&(1<<j):
                        child=m|(1<<j)
                        v=W[m][i]@(cal_stop[child] if mode=="myopic" else cal_values[child])
                        choices.append(cost+float(v.mean() if qblind else v[k]));js.append(j)
                a=js[int(np.argmin(choices))]
                if a<0:
                    outputs[i,k]=actions[m][i,k];views[i,k]=m.bit_count();masks[i,k]=m;break
                m|=1<<a
    return outputs,views,masks
def score():
    rows,fm=inputs();p=json.loads((OUT/"predictions.json").read_text())
    need(p["config"]==CFG and p["script_sha256"]==digest(Path(__file__)) and p["stage_sha256"]==STAGE and p["pilot_sha256"]==PILOT,"binding")
    need([r["fold"] for r in p["records"]]==list(range(5)),"fold records")
    allrows=[];fold_info=[]
    queries=np.array(CFG["queries"])
    for f,rec in enumerate(p["records"]):
        cf=(f+1)%5;need(rec["policy_fold"]==cf,"policy fold")
        def part(name,g):
            rs=rec["parts"][name];idx=[r["index"] for r in rs]
            need(idx==[i for i,r in enumerate(rows) if fm[r["plant"]]==g] and len(idx)%5==0,"part inventory")
            v=np.array([r["prediction"] for r in rs]).reshape(-1,5);need(np.isfinite(v).all(),"prediction")
            rr=[rows[i] for i in idx[::5]]
            return v,np.array([r["count"] for r in rr]),np.array([r["plant"] for r in rr]),rr
        c,cy,cg,_=part("policy",cf);x,y,g,rr=part("evaluation",f)
        C=(cy[:,None]>=queries).astype(int);Y=(y[:,None]>=queries).astype(int)
        wc={m:kernel(c,c,cg,m,True) for m in MASKS};wx={m:kernel(x,c,cg,m) for m in MASKS}
        cs={};ca={};xs={};xa={}
        for m in MASKS:
            cs[m],ca[m]=terminal(wc[m]@C);xs[m],xa[m]=terminal(wx[m]@C)
        fold_info.append({"fold":f,"policy_days":len(c),"evaluation_days":len(x),"policy_positive_counts":C.sum(0).tolist(),"evaluation_positive_counts":Y.sum(0).tolist()})
        for cost in CFG["costs"]:
            preds={}
            for name,m in (("fixed108",START),("all_views",FULL)):
                preds[name]=(xa[m],np.full(Y.shape,m.bit_count()),np.full(Y.shape,m))
            # Best fixed subset chosen solely on leave-plant-out policy labels.
            best=[]
            for k in range(len(queries)):
                best.append(min(MASKS,key=lambda m:(float(actual(ca[m][:,k],C[:,k]).mean())+cost*(m.bit_count()-1),m)))
            preds["calibrated_fixed_subset"]=(np.column_stack([xa[m][:,k] for k,m in enumerate(best)]),np.tile([m.bit_count() for m in best],(len(x),1)),np.tile(best,(len(x),1)))
            for name,mode,blind in (("query_myopic","myopic",False),("query_fitted_value","nonmyopic",False),("query_blind_fitted_value","nonmyopic",True)):
                fitstop={m:np.repeat(cs[m].mean(1,keepdims=True),len(queries),axis=1) for m in MASKS} if blind else cs
                vals=fit_policy(wc,fitstop,cost,mode)
                preds[name]=rollout(wx,xs,xa,cs,vals,cost,mode,blind)
            for name,(a,v,m) in preds.items():
                need(np.all(v>=1) and np.all(v<=5) and np.all((m&START)>0),"acquisition accounting")
                loss=actual(a,Y)
                for i,r in enumerate(rr):
                    for k,t in enumerate(queries):
                        allrows.append({"fold":f,"plant":r["plant"],"day":r["day"],"threshold":int(t),"cost":cost,"method":name,"truth":int(Y[i,k]),"action":int(a[i,k]),"views":int(v[i,k]),"mask":int(m[i,k]),"terminal_loss":float(loss[i,k]),"total_loss":float(loss[i,k]+cost*(v[i,k]-1))})
    need(len(allrows)==856*4*3*6,"episode inventory")
    def summary(rs):
        return {"episodes":len(rs),"mean_views":float(np.mean([r["views"] for r in rs])),"wrong":float(np.mean([r["action"]!=2 and r["action"]!=r["truth"] for r in rs])),"withheld":float(np.mean([r["action"]==2 for r in rs])),"terminal_loss":float(np.mean([r["terminal_loss"] for r in rs])),"total_loss":float(np.mean([r["total_loss"] for r in rs]))}
    table={}
    for cost in CFG["costs"]:
        table[str(cost)]={}
        for name in sorted({r["method"] for r in allrows}):
            rs=[r for r in allrows if r["cost"]==cost and r["method"]==name]
            z=summary(rs);ps=[summary([r for r in rs if r["plant"]==g]) for g in sorted({r["plant"] for r in rs})]
            z["plant_equal_total_loss"]=float(np.mean([r["total_loss"] for r in ps]));z["by_threshold"]={str(q):summary([r for r in rs if r["threshold"]==q]) for q in CFG["queries"]}
            table[str(cost)][name]=z
    t=table[str(CFG["primary_cost"])];candidate=t["query_fitted_value"];best=min((n for n in t if n!="query_fitted_value"),key=lambda n:t[n]["total_loss"])
    b=t[best]["total_loss"];gain=1-candidate["total_loss"]/b if b>0 else None
    saved=5-candidate["mean_views"];criteria={"five_percent_over_best":gain is not None and gain>=.05,"one_view_saved":saved>=1}
    write(OUT/"episodes.json",allrows)
    out={"config":CFG,"predictions_sha256":digest(OUT/"predictions.json"),"episodes_sha256":digest(OUT/"episodes.json"),"folds":fold_info,"results":table,"primary_best_other":best,"primary_relative_gain":gain,"primary_views_saved":saved,"criteria":criteria,"conventional_policy_gate_pass":all(criteria.values()),"novelty_established":False,"independent_test":False,"actual_agent_evaluated":False}
    write(OUT/"score.json",out);print(json.dumps(out,indent=2));print("DECISION_SCORE_SHA256="+digest(OUT/"score.json"));print("DECISION_POLICY_COMPLETE=true")
def selftest():
    need(len(MASKS)==16,"mask inventory")
    p=np.array([[.1,.5,.9]]);loss,a=terminal(p);need(a.tolist()==[[0,2,1]] and np.allclose(loss,[[.1,.25,.1]]),"terminal action")
    x=np.array([[1.]*5,[2.]*5,[3.]*5]);w=kernel(x,x,np.array(["a","b","c"]),START,True)
    need(np.allclose(w.sum(1),1) and np.all(np.diag(w)==0),"kernel exclusion")
    s={m:np.full((3,4),.2) for m in MASKS}
    W={m:w for m in MASKS};v=fit_policy(W,s,.025,"nonmyopic")
    need(np.allclose(v[START],.2),"stop fixture")
    print("DECISION_POLICY_SELFTEST_PASS=true")
if __name__=="__main__":
    os.umask(0o077);selftest()
    need(not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY","WANDB_API_KEY")),"credential guard")
    need(len(sys.argv)==2 and sys.argv[1] in ("selftest","train","score"),"mode")
    if sys.argv[1]=="train":train()
    elif sys.argv[1]=="score":score()
