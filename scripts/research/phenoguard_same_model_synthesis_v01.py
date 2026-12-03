"""Same-model measurement/decision evidence synthesis for closed Sprint 44.
Post-hoc diagnostic, not a new advancement gate or acquisition-policy variant.
Reads only sealed development plans, predictions, scores and episodes.
No image/annotation payload access, training, policy fit, or protected release.
"""
from pathlib import Path
from collections import defaultdict
import hashlib,json,os
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
ST=ROOT/"data/_staging"
MV=ST/"phenoguard_sorghum_multiview_dev_v0.1"
D=ST/"phenoguard_sorghum_decision_dev_v0.1"
PM=ST/"phenoguard_sorghum_decision_postmortem_v0.1"
OUT=ST/"phenoguard_same_model_synthesis_v0.1"
PINS={
 "stage":"a4d265d9d74ccf9c928ad80383bae4f71b871f14feef704c2943b2dfe62f54e2",
 "predictions":"d76db91fd2d18de9cc7aced222017c69a04ce7534883b1af4a0c730c3d74897b",
 "score":"d207da0f5abfb8a5221c851302d2d2a5ff5c96e7c36329d5f98e6f6cdfa39965",
 "episodes":"3a613f0d5599060f702f05652b10b7e11b20ea9a45eb3f6b4d63ca050b4d4f31",
 "postmortem":"0e184fd653cd1970e5182f1709367fe8b47fb9aa07826d682f3897bd44e33e26"}
CFG={"scope":"POST_HOC_SAME_MODEL_DESCRIPTIVE_SYNTHESIS","primary_cost":.025,"thresholds":[5,7,9,11],"angles":[0,36,72,108,144],"plants":55,"days":856,"seed":20261203,"bootstrap_draws":10000,
     "comparison":"same Sprint 44 CNN predictions, fixed108 versus all-view mean; exact existing terminal policy episodes; no new policy",
     "uncertainty":"stratified resampling of plants within five outer evaluation folds, conditional on frozen fitted models; descriptive percentile sensitivity only, not formal generalisation confidence intervals"}
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p,h):
    need(sha(p)==h,"sealed input drift: "+p.name);return json.loads(p.read_text())
def write(p,v):
    with p.open("x") as f:json.dump(v,f,indent=2,allow_nan=False);f.write("\n")
def summarize(a):
    # Columns: fixed MSE, all mean MSE, fixed MAE, all mean MAE,
    # fixed terminal loss, all-view terminal loss, fixed total loss,
    # all-view total loss, sequential total loss.
    z=a.mean(0)
    return {"fixed_mse":float(z[0]),"all_mean_mse":float(z[1]),"mse_difference_all_minus_fixed":float(z[1]-z[0]),
            "mse_relative_reduction":float(1-z[1]/z[0]) if z[0]>0 else None,
            "fixed_mae":float(z[2]),"all_mean_mae":float(z[3]),"mae_difference_all_minus_fixed":float(z[3]-z[2]),
            "fixed_terminal_loss":float(z[4]),"all_view_terminal_loss":float(z[5]),"terminal_difference_all_minus_fixed":float(z[5]-z[4]),
            "fixed_total_loss":float(z[6]),"all_view_total_loss":float(z[7]),"sequential_total_loss":float(z[8]),
            "total_difference_all_minus_fixed":float(z[7]-z[6]),"total_difference_sequential_minus_fixed":float(z[8]-z[6])}
def main():
    os.umask(0o077);need(not OUT.exists(),"preserve previous synthesis")
    stage=read(MV/"stage.json",PINS["stage"])
    plan=read(MV/"plan.json",stage["plan_sha256"])
    pred=read(D/"predictions.json",PINS["predictions"])
    score=read(D/"score.json",PINS["score"])
    ep=read(D/"episodes.json",PINS["episodes"])
    post=read(PM/"receipt.json",PINS["postmortem"])
    need(stage["decoded"]==4280 and stage["reserved_images_decoded"]==0,"stage scope")
    need(pred["stage_sha256"]==PINS["stage"] and score["predictions_sha256"]==PINS["predictions"] and score["episodes_sha256"]==PINS["episodes"],"binding")
    need(post["score_sha256"]==PINS["score"] and not post["original_gate_pass"] and not score["conventional_policy_gate_pass"],"closed gate")
    need(pred["config"]==score["config"] and score["config"]["queries"]==CFG["thresholds"] and score["config"]["primary_cost"]==CFG["primary_cost"],"protocol")
    rows=plan["rows"];fm=plan["fold_by_plant"]
    need(len(rows)==4280 and len(fm)==55,"plan population")
    look={(e["fold"],e["plant"],e["day"],e["threshold"],e["cost"],e["method"]):e for e in ep}
    need(len(look)==len(ep)==856*4*3*6,"episode inventory")
    need([r["fold"] for r in pred["records"]]==list(range(5)),"outer records")
    per=[];folds=[];threshold_data=defaultdict(list);decomposition=[]
    for f,rec in enumerate(pred["records"]):
        rr=rec["parts"]["evaluation"];ix=[r["index"] for r in rr]
        need(ix==[i for i,r in enumerate(rows) if fm[r["plant"]]==f] and len(ix)%5==0,"held-out prediction identity")
        z=np.array([r["prediction"] for r in rr],float).reshape(-1,5)
        need(np.isfinite(z).all(),"finite predictions")
        for i,v in enumerate(z):
            group=[rows[j] for j in ix[5*i:5*i+5]]
            need([r["angle"] for r in group]==CFG["angles"] and len({(r["plant"],r["day"],r["count"]) for r in group})==1,"day identity")
            r=group[0];y=r["count"];plant=r["plant"];day=r["day"]
            e1=v[3]-y;ea=v.mean()-y;ms=[]
            for q in CFG["thresholds"]:
                key=(f,plant,day,q,CFG["primary_cost"])
                es=[look[key+(m,)] for m in ("fixed108","all_views","query_fitted_value")]
                need(all(e["truth"]==int(y>=q) for e in es),"reference binding")
                need(es[0]["views"]==1 and es[1]["views"]==5,"view accounting")
                ms.append([es[0]["terminal_loss"],es[1]["terminal_loss"],es[0]["total_loss"],es[1]["total_loss"],es[2]["total_loss"]])
                threshold_data[q].append([es[1]["terminal_loss"]-es[0]["terminal_loss"],es[2]["total_loss"]-es[0]["total_loss"]])
            a=[float(e1**2),float(ea**2),float(abs(e1)),float(abs(ea))]+np.mean(ms,axis=0).tolist()
            per.append((f,plant,day,a))
            decomposition.append([float(np.mean((v-y)**2)),float(ea**2),float(np.mean((v-v.mean())**2))])
    need(len(per)==856 and len({(p,d) for _,p,d,_ in per})==856,"day completeness")
    A=np.array([a for *_,a in per]);g=np.array([p for _,p,_,_ in per])
    G=sorted(set(g));need(len(G)==55,"plant count")
    P=np.stack([A[g==p].mean(0) for p in G]);F=np.array([fm[p] for p in G])
    day=summarize(A);plant=summarize(P)
    original=score["results"][str(CFG["primary_cost"])]
    for k,m in (("fixed_total_loss","fixed108"),("all_view_total_loss","all_views"),("sequential_total_loss","query_fitted_value")):
        need(abs(day[k]-original[m]["total_loss"])<1e-12,"published score replay "+k)
    for k,m in (("fixed_total_loss","fixed108"),("all_view_total_loss","all_views"),("sequential_total_loss","query_fitted_value")):
        need(abs(plant[k]-original[m]["plant_equal_total_loss"])<1e-12,"plant score replay "+k)
    diff=P[:,[1,5,7,8]]-P[:,[0,4,6,6]]
    rng=np.random.default_rng(CFG["seed"])
    draws=[]
    for f in range(5):
        p=diff[F==f];need(len(p)==11,"fold group count")
        draws.append(p[rng.integers(0,len(p),size=(CFG["bootstrap_draws"],len(p)))].mean(1))
    bs=np.mean(draws,axis=0)
    names=["mse_all_minus_fixed","terminal_all_minus_fixed","total_all_minus_fixed","total_sequential_minus_fixed"]
    sensitivity={n:{"difference":float(diff[:,i].mean()),"descriptive_percentiles_2_5_97_5":np.percentile(bs[:,i],[2.5,97.5]).tolist(),
                    "plants_better":int((diff[:,i]<-1e-12).sum()),"plants_tied":int((abs(diff[:,i])<=1e-12).sum()),"plants_worse":int((diff[:,i]>1e-12).sum())} for i,n in enumerate(names)}
    # Strictly descriptive joint signs; no post-hoc subgroup gate.
    joint={}
    for j in (1,2):
        key=names[j];joint[key]={}
        for i,lab in ((-1,"better"),(0,"tie"),(1,"worse")):
            for k,lab2 in ((-1,"better"),(0,"tie"),(1,"worse")):
                s=lambda x:np.where(abs(x)<=1e-12,0,np.sign(x))
                joint[key]["mse_"+lab+"_decision_"+lab2]=int(((s(diff[:,0])==i)&(s(diff[:,j])==k)).sum())
        need(sum(joint[key].values())==55,"joint sign inventory")
    for f in range(5):
        folds.append({"fold":f,"plants":11,"plant_equal":summarize(P[F==f])})
    dec=np.array(decomposition).mean(0)
    need(abs(dec[0]-dec[1]-dec[2])<1e-10,"known MSE identity replay")
    result={"config":CFG,"input_sha256":PINS,"script_sha256":sha(Path(__file__)),
        "day_equal":day,"plant_equal":plant,"folds":folds,"plant_resampling_sensitivity":sensitivity,"joint_plant_signs":joint,
        "within_view_mse_identity":{"average_single_view_mse":float(dec[0]),"all_mean_mse":float(dec[1]),"disagreement":float(dec[2])},
        "thresholds_descriptive":{str(q):{"days":len(v),"all_minus_fixed_terminal_loss":float(np.mean(v,axis=0)[0]),"sequential_minus_fixed_total_loss":float(np.mean(v,axis=0)[1])} for q,v in threshold_data.items()},
        "same_model_day_equal_measurement_improves_terminal_loss_not_improved":day["mse_difference_all_minus_fixed"]<0 and day["terminal_difference_all_minus_fixed"]>=0,
        "same_model_plant_equal_measurement_improves_terminal_loss_not_improved":plant["mse_difference_all_minus_fixed"]<0 and plant["terminal_difference_all_minus_fixed"]>=0,
        "original_gate_pass":False,"new_gate":None,"new_models":0,"new_policy_variants":0,"image_payload_reads":0,"annotation_payload_reads":0,"protected_payload_reads":0,
        "novelty_established":False,"independent_confirmation":False,
        "limitations":["Count MSE and kernel threshold decisions are separate downstream functionals of the same fitted CNN outputs, not the same loss.","All-view terminal rule is frozen and may be suboptimal. More information cannot worsen population-optimal Bayes risk when ignoring it is allowed and acquisition is free.","Post-hoc development analysis, overlapping training sets across rotations. Percentile plant resampling is conditional sensitivity, not a valid retraining or population uncertainty guarantee.","No scientific biological treatment effect, actual agent or hardware acquisition claim."]}
    OUT.mkdir(mode=0o700);write(OUT/"receipt.json",result)
    print(json.dumps(result,indent=2,allow_nan=False));print("SAME_MODEL_SYNTHESIS_SHA256="+sha(OUT/"receipt.json"))
if __name__=="__main__":main()
