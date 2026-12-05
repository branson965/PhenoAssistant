"""Final descriptive postmortem of the closed sorghum decision gate.
No new models, no fitting of a new acquisition policy, no new source access.
No-view comparator and clairvoyant fixed-terminal-rule bound are post hoc.
Neither changes the failed preregistered gate.
"""
from pathlib import Path
import sys,json,os
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_sorghum_decision_dev_v01 as d
SCORE="d207da0f5abfb8a5221c851302d2d2a5ff5c96e7c36329d5f98e6f6cdfa39965"
PRED="d76db91fd2d18de9cc7aced222017c69a04ce7534883b1af4a0c730c3d74897b"
EP="3a613f0d5599060f702f05652b10b7e11b20ea9a45eb3f6b4d63ca050b4d4f31"
OUT=d.base.ST/"phenoguard_sorghum_decision_postmortem_v0.1"
need,read,write,digest=d.need,d.read,d.write,d.digest
def main():
    os.umask(0o077);need(not OUT.exists(),"preserve postmortem")
    score=read(d.OUT/"score.json",SCORE)
    pred=read(d.OUT/"predictions.json",PRED)
    eps=read(d.OUT/"episodes.json",EP)
    need(not score["conventional_policy_gate_pass"] and score["primary_best_other"]=="fixed108","closed gate")
    need(score["predictions_sha256"]==PRED and score["episodes_sha256"]==EP and pred["config"]==d.CFG,"receipt binding")
    need(pred["script_sha256"]==digest(Path(d.__file__)),"original policy code drift")
    rows,fm=d.inputs();q=np.array(d.CFG["queries"])
    lookup={(r["fold"],r["plant"],r["day"],r["threshold"],r["cost"],r["method"]):r for r in eps}
    need(len(lookup)==len(eps)==856*4*3*6,"episode uniqueness")
    result=[]
    for f,rec in enumerate(pred["records"]):
        cf=(f+1)%5
        need(rec["fold"]==f and rec["policy_fold"]==cf,"fold")
        def part(name,g):
            rs=rec["parts"][name];idx=[r["index"] for r in rs]
            need(idx==[i for i,r in enumerate(rows) if fm[r["plant"]]==g] and len(idx)%5==0,"inventory")
            v=np.array([r["prediction"] for r in rs]).reshape(-1,5)
            rr=[rows[i] for i in idx[::5]]
            return v,np.array([r["count"] for r in rr]),np.array([r["plant"] for r in rr]),rr
        c,cy,cg,_=part("policy",cf);x,y,g,rr=part("evaluation",f)
        C=(cy[:,None]>=q).astype(int);Y=(y[:,None]>=q).astype(int)
        _,inv,n=np.unique(cg,return_inverse=True,return_counts=True)
        w=1./n[inv];prior=(w[:,None]*C).sum(0)/w.sum()
        _,a0=d.terminal(prior)
        acts={m:d.terminal(d.kernel(x,c,cg,m)@C)[1] for m in d.MASKS}
        losses={m:d.actual(a,Y) for m,a in acts.items()}
        priorloss=d.actual(np.broadcast_to(a0,Y.shape),Y)
        for cost in d.CFG["costs"]:
            stack=np.stack([losses[m]+cost*(m.bit_count()-1) for m in d.MASKS])
            best=stack.min(0)
            for i,r in enumerate(rr):
                for k,t in enumerate(q):
                    key=(f,r["plant"],r["day"],int(t),cost)
                    fixed=lookup[key+("fixed108",)];allv=lookup[key+("all_views",)];seq=lookup[key+("query_fitted_value",)]
                    need(fixed["truth"]==allv["truth"]==seq["truth"]==int(Y[i,k]),"reference replay")
                    need(fixed["action"]==acts[d.START][i,k] and allv["action"]==acts[d.FULL][i,k],"terminal replay")
                    need(abs(fixed["total_loss"]-losses[d.START][i,k])<1e-12 and abs(allv["total_loss"]-losses[d.FULL][i,k]-4*cost)<1e-12,"loss replay")
                    result.append({"plant":r["plant"],"threshold":int(t),"cost":cost,"truth":int(Y[i,k]),
                    "fixed":fixed["total_loss"],"all_views":allv["total_loss"],"sequential":seq["total_loss"],
                    "no_view":float(priorloss[i,k]),"clairvoyant_subset":float(best[i,k]),
                    "fixed_terminal":fixed["terminal_loss"],"all_terminal":allv["terminal_loss"],
                    "all_action_differs":fixed["action"]!=allv["action"]})
    need(len(result)==856*4*3,"postmortem inventory")
    def summarize(rs):
        mean=lambda k:float(np.mean([r[k] for r in rs]))
        z={k:mean(k) for k in ("fixed","all_views","sequential","no_view","clairvoyant_subset")}
        z.update(positive_prevalence=mean("truth"),action_change_rate=mean("all_action_differs"),
                 all_view_terminal_improves=int(sum(r["all_terminal"]<r["fixed_terminal"] for r in rs)),
                 all_view_terminal_worsens=int(sum(r["all_terminal"]>r["fixed_terminal"] for r in rs)),
                 all_view_terminal_ties=int(sum(r["all_terminal"]==r["fixed_terminal"] for r in rs)),
                 episodes=len(rs))
        z["clairvoyant_gain_vs_fixed"]=1-z["clairvoyant_subset"]/z["fixed"] if z["fixed"] else None
        return z
    tables={}
    for cost in d.CFG["costs"]:
        rs=[r for r in result if r["cost"]==cost]
        t=summarize(rs)
        t["by_threshold"]={str(q):summarize([r for r in rs if r["threshold"]==q]) for q in d.CFG["queries"]}
        ps=[summarize([r for r in rs if r["plant"]==g]) for g in sorted({r["plant"] for r in rs})]
        t["plant_equal_losses"]={k:float(np.mean([r[k] for r in ps])) for k in ("fixed","all_views","sequential","no_view","clairvoyant_subset")}
        t["plants_sequential_better_than_fixed"]=sum(r["sequential"]<r["fixed"] for r in ps)
        for key,orig in (("fixed","fixed108"),("all_views","all_views"),("sequential","query_fitted_value")):
            need(abs(t[key]-score["results"][str(cost)][orig]["total_loss"])<1e-12,"aggregate replay")
        tables[str(cost)]=t
    OUT.mkdir(mode=0o700)
    r={"scope":"POST_HOC_CLOSED_DEVELOPMENT_POSTMORTEM","score_sha256":SCORE,"predictions_sha256":PRED,"episodes_sha256":EP,
       "script_sha256":digest(Path(__file__)),"results":tables,"original_gate_pass":False,"new_gate":None,
       "new_models":0,"gpu_calls":0,"reserved_payload_reads":0,"independent_test":False,"novelty_established":False,
       "limitations":["No-view terminal action uses equal-plant weighted policy-fold prevalence; initial view was free for all original policies, so no cost refund.","Clairvoyant minimum chooses subset using evaluation reference and is only an unattainable lower bound for this frozen family of terminal rules, not a bound for all possible policies.","No statistical independence claim or retraining uncertainty estimate. No new method selection authorised."]}
    write(OUT/"receipt.json",r);print(json.dumps(r,indent=2,allow_nan=False));print("DECISION_POSTMORTEM_SHA256="+digest(OUT/"receipt.json"))
if __name__=="__main__":main()
