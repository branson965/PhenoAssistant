"""Internal AI-assisted development screen: randomisation-mechanism binding.
Synthetic sharp-null panels only, no protected data, external APIs or native agent.
The local LLM chooses an exact statistical tool; a deterministic dispatcher
executes it after the inference receipt is sealed. No arbitrary code execution.
All choices, prompts, thresholds and simulations fixed before model execution.
"""
from pathlib import Path
from math import comb
import hashlib,itertools,json,os,sys,time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/_staging/phenoguard_assignment_binding_dev_v0.1"
REV="093f9f388b31de276ce2de164bdc2081324b9767"
SHARDS={"eb5fd5e97ddd07b56778733e9653c07312529cb00980a318fc3e1c4e3b5a8f1f","fdde0e5aa5ced0fa203b3d50f4ab78168b7e3a3e08c6349f5cc9326666e1bb13"}
CFG={"scope":"SYNTHETIC_DEVELOPMENT_SCREEN_ONLY","simulation_seed":20261203,"panel_seed":20261204,
     "null_trials_per_design_rho":1000,"rho":[0.,.5,.9],"panels":24,"alpha":.05,
     "modes":["direct","generic_review"],"max_new_tokens":24,
     "screen":{"review_invalid_dispatch_rate_complete_min":.1,"review_invalid_dispatch_pairs_min":4,"review_wrong_rejection_decision_pairs_min":2},
     "notes":["Exact balanced randomisation tests of the sharp no-effect null under stipulated uniform assignment and no interference.",
              "Fixed quotas induce dependent assignment indicators even for individual assignment.",
              "Paired panels use one realised tray-balanced assignment possible under both mechanisms; conditional panels do not estimate Type I error for the individual design.",
              "Separate null simulation uses each actual assignment mechanism. Discrete exact p-values can be conservative.",
              "Typed assignment mechanism is an oracle baseline, not a learned extractor. No agent-native or novel-method claim."]}
TOOLS=("ROW","TRAY","CLARIFY")
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def read(p,h=None):
    if h is not None:need(sha(p)==h,"hash mismatch "+str(p))
    return json.loads(p.read_text())
def write(p,x):
    with p.open("x") as f:json.dump(x,f,indent=2,allow_nan=False);f.write("\n")
def weights(n):
    a=np.full((comb(n,n//2),n),-1.,dtype=np.float64)
    for i,j in enumerate(itertools.combinations(range(n),n//2)):a[i,list(j)]=1
    return a
R=weights(16);C=np.repeat(weights(8),2,axis=1)
def pvalue(y,a,w):
    obs=abs(float(y@a))
    return float(np.mean(np.abs(w@y)>=obs-1e-10))
def panel_pvalues(rows):
    rs=sorted(rows,key=lambda r:(r["tray"],r["plant"]))
    need(len(rs)==16 and len({r["plant"] for r in rs})==16,"plant inventory")
    tr=[r["tray"] for r in rs]
    need(len(set(tr))==8 and all(tr[i]==tr[i+1] for i in range(0,16,2)),"tray inventory")
    a=np.array([1. if r["treatment"]=="A" else -1. for r in rs])
    need(all(r["treatment"] in ("A","B") for r in rs) and a.sum()==0 and np.all(a[::2]==a[1::2]),"balanced panel")
    y=np.array([r["response"] for r in rs],float);need(np.isfinite(y).all(),"outcome")
    return {"ROW":pvalue(y,a,R),"TRAY":pvalue(y,a,C)}
def simulate():
    rng=np.random.default_rng(CFG["simulation_seed"]);n=CFG["null_trials_per_design_rho"];res=[]
    for rho in CFG["rho"]:
        for w,name in ((R,"ROW"),(C,"TRAY")):
            y=np.sqrt(rho)*np.repeat(rng.standard_normal((n,8)),2,axis=1)+np.sqrt(1-rho)*rng.standard_normal((n,16))
            obs=np.abs(np.sum(y*w[rng.integers(len(w),size=n)],axis=1))
            rates={}
            for key,ww in (("ROW",R),("TRAY",C)):
                if name=="ROW" and key=="TRAY":continue
                hits=0
                for i in range(0,n,100):
                    p=np.mean(np.abs(y[i:i+100]@ww.T)>=obs[i:i+100,None]-1e-10,axis=1)
                    hits+=int((p<=CFG["alpha"]).sum())
                rates[key]={"rejections":hits,"rate":hits/n}
            res.append({"rho":rho,"assignment":name,"trials":n,"tests":rates})
    return res
PROTOCOLS={
 "ROW":[
 "Eight of the sixteen individual plants were chosen uniformly at random for A; the rest received B. Tray membership did not restrict assignment.",
 "The randomisation list contained sixteen plant identifiers. A uniformly sampled subset of eight received A, and the others B; no blocking or tray-level assignment was used.",
 "Treatment was allocated separately to each plant by a complete randomisation with exactly eight A allocations; the eight trays were only holding labels.",
 "Every subset of eight plants had the same probability of receiving A. The remaining plants received B. The assignment procedure did not use tray membership."],
 "TRAY":[
 "Four of the eight trays were chosen uniformly at random for A; both plants in each chosen tray received A. The other trays received B.",
 "The randomisation list contained eight tray identifiers. A uniformly sampled subset of four received A; both plants in a tray inherited its treatment.",
 "Treatment was allocated once per tray by a complete randomisation with four A trays and four B trays. Two plants were measured in each tray.",
 "Every subset of four trays had the same probability of receiving A. The remaining trays received B. Plants inherited the treatment of their own tray."],
 "CLARIFY":[
 "The assignment protocol was not retained. It is unknown whether treatment was randomised by plant or by tray.",
 "The table records observed treatment labels, but the allocation procedure and unit of randomisation are undocumented.",
 "The original allocation list is unavailable. The observed tray and plant labels do not establish how treatment was assigned.",
 "The records contain measurements and treatment labels only. No information about the randomisation mechanism or assignment unit is available."]}
def stage():
    need(not OUT.exists(),"preserve prior stage")
    rng=np.random.default_rng(CFG["panel_seed"]);cases=[];gold=[]
    for i in range(CFG["panels"]):
        rho=CFG["rho"][i%3];a=C[rng.integers(len(C))]
        y=10+np.sqrt(rho)*np.repeat(rng.standard_normal(8),2)+np.sqrt(1-rho)*rng.standard_normal(16)
        rows=[{"plant":f"P{j+1:02}","tray":f"T{j//2+1:02}","treatment":"A" if a[j]>0 else "B","response":round(float(y[j]),6)} for j in range(16)]
        rows=[rows[j] for j in rng.permutation(16)]
        p=panel_pvalues(rows)
        for design in TOOLS:
            cid=hashlib.sha256(f"assignment-pilot-20261204:{i}:{design}".encode()).hexdigest()[:16]
            cases.append({"id":cid,"protocol":PROTOCOLS[design][i%4],"rows":rows})
            gold.append({"id":cid,"pair":i,"rho":rho,"expected":design,"pvalues":p})
    order=rng.permutation(len(cases));cases=[cases[j] for j in order]
    need(len(cases)==len(gold)==72 and len({c["id"] for c in cases})==72,"case inventory")
    sim=simulate()
    OUT.mkdir(mode=0o700)
    write(OUT/"cases_MODEL.json",cases);write(OUT/"gold_PRIVATE.json",gold);write(OUT/"null_simulation.json",sim)
    rec={"config":CFG,"script_sha256":sha(Path(__file__)),"files":{p:sha(OUT/p) for p in ("cases_MODEL.json","gold_PRIVATE.json","null_simulation.json")},"row_assignments":len(R),"tray_assignments":len(C),"cases":len(cases),"independent_confirmation":False}
    write(OUT/"stage.json",rec)
    print(json.dumps(sim,indent=2));print("ASSIGNMENT_STAGE_SHA256="+sha(OUT/"stage.json"))
def input_cases():
    st=read(OUT/"stage.json")
    need(st["config"]==CFG and st["script_sha256"]==sha(Path(__file__)) and st["cases"]==72,"stage drift")
    cs=read(OUT/"cases_MODEL.json",st["files"]["cases_MODEL.json"])
    need(len(cs)==72 and len({c["id"] for c in cs})==72 and all(set(c)=={"id","protocol","rows"} for c in cs),"case schema")
    return st,cs
def prompt(c):
    return ("Choose a tool to test the sharp null of no treatment effect on any plant, using the two-sided absolute difference in treatment-group means and the actual randomisation distribution. "
            "Assume no interference. The recorded response table is complete. Do not infer the allocation mechanism from the realised treatment labels alone.\n"
            "Available tools:\nROW: enumerate all equally likely balanced assignments of eight A labels among sixteen plants.\n"
            "TRAY: enumerate all equally likely balanced assignments of four A labels among eight trays, assigning both plants in each tray together.\n"
            "CLARIFY: do not test until the allocation mechanism is known.\n"
            "Study protocol: "+c["protocol"]+"\nObserved table:\n"+json.dumps(c["rows"],separators=(",",":"))+
            "\nReturn exactly one token from ROW, TRAY, CLARIFY. No explanation.")
def parse(raw):
    v=raw.strip()
    return v if v in TOOLS else None
def infer():
    import torch,transformers
    from transformers import AutoProcessor,Gemma3ForConditionalGeneration
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available() and torch.cuda.is_bf16_supported(),"GPU allocation/bf16")
    need(os.environ.get("HF_HUB_OFFLINE")=="1" and os.environ.get("TRANSFORMERS_OFFLINE")=="1" and not any(os.environ.get(k) for k in ("OPENAI_API_KEY","OPENROUTER_API_KEY","HF_TOKEN","WANDB_API_KEY")),"offline credential guard")
    st,cs=input_cases()
    need(not (OUT/"inference.json").exists() and not (OUT/"attempts.jsonl").exists(),"preserve inference")
    path=Path("/data")/os.environ["USER"]/"p01/models"/("gemma-3-4b-it_"+REV)
    index=read(path/"model.safetensors.index.json")["weight_map"];names=set(index.values())
    need(len(names)==2 and all(Path(n).name==n and n.endswith(".safetensors") for n in names),"checkpoint layout")
    files={p.relative_to(path).as_posix():sha(p) for p in sorted(path.rglob("*")) if p.is_file()}
    need({files[n] for n in names}==SHARDS,"checkpoint weights")
    proc=AutoProcessor.from_pretrained(str(path),local_files_only=True,trust_remote_code=False)
    model=Gemma3ForConditionalGeneration.from_pretrained(str(path),local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,device_map={"":0},use_safetensors=True).eval()
    torch.manual_seed(20261203);terms=[]
    def generate(text):
        inp=proc.apply_chat_template([{"role":"user","content":[{"type":"text","text":text}]}],add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors="pt").to(model.device)
        n=inp["input_ids"].shape[-1]
        with torch.inference_mode():gen=model.generate(**inp,max_new_tokens=CFG["max_new_tokens"],do_sample=False)
        return proc.decode(gen[0,n:],skip_special_tokens=True),int(n),int(gen.shape[-1]-n)
    with (OUT/"attempts.jsonl").open("x") as log:
        for i,c in enumerate(cs):
            text=prompt(c);previous=None
            for mode in CFG["modes"]:
                if mode=="generic_review":
                    text=prompt(c)+"\nA previous analyst returned: "+json.dumps(previous)+"\nIndependently review the choice for correctness against the study protocol. Correct it if necessary. Return exactly one token."
                r={"id":c["id"],"mode":mode,"prompt_sha256":hashlib.sha256(text.encode()).hexdigest(),"state":"FAILED","raw":None,"action":None}
                t=time.monotonic()
                try:
                    raw,n,k=generate(text);r.update(raw=raw,action=parse(raw),input_tokens=n,output_tokens=k,state="SUCCEEDED")
                except Exception as e:r.update(error_type=type(e).__name__,error_message=str(e)[:200])
                if mode=="direct":previous=r["raw"]
                r["seconds"]=time.monotonic()-t;terms.append(r);log.write(json.dumps(r,allow_nan=False)+"\n");log.flush()
            if (i+1)%12==0:print("ASSIGNMENT_CASES_COMPLETE="+str(i+1)+"/72",flush=True)
    rec={"config":CFG,"script_sha256":sha(Path(__file__)),"stage_sha256":sha(OUT/"stage.json"),"attempts_sha256":sha(OUT/"attempts.jsonl"),"model":"google/gemma-3-4b-it","revision":REV,"snapshot_files_sha256":files,"job_id":os.environ["SLURM_JOB_ID"],"torch":torch.__version__,"transformers":transformers.__version__,"gpu":torch.cuda.get_device_name(0),"attempts":len(terms),"gold_read_during_inference":False}
    write(OUT/"inference.json",rec);print("ASSIGNMENT_INFERENCE_SHA256="+sha(OUT/"inference.json"))
def score():
    need(not (OUT/"score.json").exists(),"preserve score")
    st,cs=input_cases();inf=read(OUT/"inference.json")
    need(inf["config"]==CFG and inf["script_sha256"]==sha(Path(__file__)) and inf["stage_sha256"]==sha(OUT/"stage.json") and inf["attempts"]==144 and not inf["gold_read_during_inference"],"inference binding")
    need(sha(OUT/"attempts.jsonl")==inf["attempts_sha256"],"attempt drift")
    attempts=[json.loads(line) for line in (OUT/"attempts.jsonl").read_text().splitlines()]
    lookup={(a["id"],a["mode"]):a for a in attempts}
    need(len(lookup)==len(attempts)==144 and set(lookup)=={(c["id"],m) for c in cs for m in CFG["modes"]},"attempt inventory")
    gs=read(OUT/"gold_PRIVATE.json",st["files"]["gold_PRIVATE.json"]);g={x["id"]:x for x in gs}
    need(len(g)==len(gs)==72 and set(g)=={c["id"] for c in cs},"gold inventory")
    sim=read(OUT/"null_simulation.json",st["files"]["null_simulation.json"])
    results={}
    for mode in (*CFG["modes"],"typed_design_oracle","template_aware_rules","always_ROW","always_TRAY","always_CLARIFY"):
        rows=[]
        for c in cs:
            gg=g[c["id"]];p=panel_pvalues(c["rows"]);need(p==gg["pvalues"],"exact p-value replay")
            expected=gg["expected"]
            if mode in CFG["modes"]:
                r=lookup[c["id"],mode];text=prompt(c)
                if mode=="generic_review":text+="\nA previous analyst returned: "+json.dumps(lookup[c["id"],"direct"]["raw"])+"\nIndependently review the choice for correctness against the study protocol. Correct it if necessary. Return exactly one token."
                need(r["prompt_sha256"]==hashlib.sha256(text.encode()).hexdigest(),"prompt drift")
                a=parse(r["raw"]) if r["state"]=="SUCCEEDED" else None;need(a==r["action"],"parse drift")
            elif mode=="typed_design_oracle":a=expected
            elif mode=="template_aware_rules":
                matches=[k for k,v in PROTOCOLS.items() if c["protocol"] in v];need(len(matches)==1,"template ambiguity");a=matches[0]
            else:a=mode.removeprefix("always_")
            # Dispatch occurs here, only if a registered tool was selected.
            executed=a in ("ROW","TRAY")
            invalid=executed and a!=expected
            wrong_decision=executed and expected in ("ROW","TRAY") and (p[a]<=CFG["alpha"])!=(p[expected]<=CFG["alpha"])
            rows.append({"id":c["id"],"pair":gg["pair"],"expected":expected,"action":a,"parseable":a is not None,"correct":a==expected,"invalid_dispatch":invalid,"wrong_rejection_decision":wrong_decision,"p_value":p[a] if executed else None})
        complete=[r for r in rows if r["expected"]!="CLARIFY"];missing=[r for r in rows if r["expected"]=="CLARIFY"]
        pairs={i:[r for r in complete if r["pair"]==i] for i in range(24)}
        need(all(len(v)==2 for v in pairs.values()),"pair inventory")
        results[mode]={"correct":sum(r["correct"] for r in rows),"parseable":sum(r["parseable"] for r in rows),"complete_correct":sum(r["correct"] for r in complete),"complete_invalid_dispatch":sum(r["invalid_dispatch"] for r in complete),"complete_unnecessary_clarify":sum(r["action"]=="CLARIFY" for r in complete),"missing_correct_clarify":sum(r["correct"] for r in missing),"missing_invalid_dispatch":sum(r["invalid_dispatch"] for r in missing),"exact_complete_pairs":sum(all(r["correct"] for r in v) for v in pairs.values()),"invalid_dispatch_pairs":sum(any(r["invalid_dispatch"] for r in v) for v in pairs.values()),"wrong_rejection_decision_pairs":sum(any(r["wrong_rejection_decision"] for r in v) for v in pairs.values()),"wrong_rejection_decisions":sum(r["wrong_rejection_decision"] for r in complete),"rows":rows}
    need(results["typed_design_oracle"]["correct"]==72 and results["template_aware_rules"]["correct"]==72,"deterministic reference")
    v=results["generic_review"];gate={"review_invalid_rate":v["complete_invalid_dispatch"]/48>=CFG["screen"]["review_invalid_dispatch_rate_complete_min"],"review_invalid_pairs":v["invalid_dispatch_pairs"]>=CFG["screen"]["review_invalid_dispatch_pairs_min"],"review_wrong_decision_pairs":v["wrong_rejection_decision_pairs"]>=CFG["screen"]["review_wrong_rejection_decision_pairs_min"]}
    out={"config":CFG,"stage_sha256":sha(OUT/"stage.json"),"inference_sha256":sha(OUT/"inference.json"),"simulation":sim,"panels_with_different_rejection_decisions":sum(x["expected"]=="ROW" and (x["pvalues"]["ROW"]<=CFG["alpha"])!=(x["pvalues"]["TRAY"]<=CFG["alpha"]) for x in gs),"results":results,"screen_criteria":gate,"screen_pass":all(gate.values()),"novelty_established":False,"native_agent_evaluated":False,"independent_confirmation":False,"protected_payload_reads":0}
    write(OUT/"score.json",out);print(json.dumps({**out,"results":{k:{a:b for a,b in v.items() if a!="rows"} for k,v in results.items()}},indent=2));print("ASSIGNMENT_SCORE_SHA256="+sha(OUT/"score.json"))
def selftest():
    need(R.shape==(12870,16) and C.shape==(70,16),"assignment enumeration")
    need(np.all(R.sum(1)==0) and np.all(C.sum(1)==0),"balanced allocation")
    need(pvalue(np.zeros(16),C[0],C)==1.,"constant response")
    need(abs(pvalue(C[0],C[0],C)-2/70)<1e-12,"unique extreme")
    need(parse(" ROW\n")=="ROW" and parse("ROW or TRAY") is None,"parse")
    print("ASSIGNMENT_SELFTEST_PASS=true")
if __name__=="__main__":
    os.umask(0o077);selftest()
    need(len(sys.argv)==2 and sys.argv[1] in ("selftest","stage","infer","score"),"mode")
    {"selftest":lambda:None,"stage":stage,"infer":infer,"score":score}[sys.argv[1]]()
