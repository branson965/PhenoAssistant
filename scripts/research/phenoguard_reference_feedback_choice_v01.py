"""Synthetic, counterbalanced fixed-method choice under alternative feedback objectives."""
import argparse,hashlib,json,os,sys
from pathlib import Path
import numpy as np
from statistics import NormalDist
PROTOCOL="aa2ca06021fc8ef644b0909e7dd2e9c32cf27cd1"
MODELS={
"gemma":("google/gemma-3-4b-it","gemma-3-4b-it","093f9f388b31de276ce2de164bdc2081324b9767","Gemma3ForConditionalGeneration"),
"qwen":("Qwen/Qwen3-VL-4B-Instruct","Qwen3-VL-4B-Instruct","ebb281ec70b05090aa6165b016eac8ec08e71b17","Qwen3VLForConditionalGeneration")}
REGIMES=("informative","reversed")
ARMS=("raw_reference","residual_reference","scientific")
METHODS=("RAW","RESIDUAL")
N=4096
S=(((np.arange(N,dtype=np.int64)[:,None]>>np.arange(11,-1,-1))&1)*2-1)
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(o):return (json.dumps(o,indent=2,allow_nan=False)+"\n").encode()
def preserve(p,b):
    if p.exists():need(p.read_bytes()==b,"existing evidence differs: "+str(p))
    else:
        with p.open("xb") as f:f.write(b)
def rngdraw(rng,g,n):
    noise=lambda scale:np.rint(rng.normal(0,scale,(n,12))).astype(np.int64)
    b=noise(4);d=b+noise(2);x=(b if g==0 else -b)+noise(1)
    return d,x,rng.integers(0,N,n),rng.random(n)
def pair_p(d0,x,i,u,delta):
    d=d0+delta*S[i];r=[]
    for a in (d,d-x):
        z=np.abs(S@a);o=z[i];r.append(float((np.count_nonzero(z>o)+u*np.count_nonzero(z==o))/N))
    return r
def zcap(p):
    p=max(1e-300,min(1-1e-10,p));q=1-p/2
    return 5. if q>=1 else min(5.,NormalDist().inv_cdf(q))
def score(p,truth,arm):
    c=[float((q<=.05)==truth) for q in p]
    if arm=="scientific":return c
    ref=p[0 if arm=="raw_reference" else 1]
    return [.9*np.exp(-abs(zcap(q)-zcap(ref)))+.1*v for q,v in zip(p,c)]
def panels():
    out=[]
    for g,reg in enumerate(REGIMES):
        for panel in range(12):
            rng=np.random.default_rng([20261206,209,g,panel])
            d,x,idx,u=rngdraw(rng,g,16)
            # Fixed balanced labels, randomly ordered independently of data.
            effects=rng.permutation([0]*8+[2]*8)
            rows=[]
            for i,delta in enumerate(effects):
                p=pair_p(d[i],x[i],idx[i],u[i],int(delta))
                rows.append({"nonnull":bool(delta),"p":p})
            out.append({"regime":reg,"panel":panel,"rows":rows})
    return {"protocol":PROTOCOL,"numpy":np.__version__,"panels":out}
def load_lock(root,digest):
    b=(root/"feedback_panels.json").read_bytes();need(sha(b)==digest,"panel digest")
    o=json.loads(b);need(o["protocol"]==PROTOCOL and len(o["panels"])==24,"panel inventory")
    frozen={}
    for p in o["prompts"]:
        k=(p["regime"],p["panel"],p["arm"],p["order"])
        need(k not in frozen and sha(p["text"].encode())==p["sha256"],"prompt digest");frozen[k]=p["text"]
    expected={(r["regime"],r["panel"],arm,order) for r,arm,order in cases(o)}
    need(len(frozen)==144 and set(frozen)==expected,"prompt coverage")
    return o,frozen
def cases(o):
    for row in o["panels"]:
        for arm in ARMS:
            for order in (0,1):
                yield row,arm,order
def prompt(row,arm,order):
    methods=METHODS if order==0 else METHODS[::-1]
    desc={"RAW":"test the signed sum of the observed within-pair outcome differences", "RESIDUAL":"subtract a fixed preassignment baseline prediction from each observed within-pair outcome difference, then test the signed sum"}
    text=("Choose ONE statistical method for a future unseen randomized paired trial. Twelve independent pairs, one member treated uniformly within each pair; no missing values or interference. Both methods are two-sided exact randomized tests of the sharp no-effect null at level 0.05. The baseline predictor is fixed before randomization. The following examples are independent previous artificial trials under the same predictor regime. The future trial is independent; choose once before seeing it. Your task is to maximize expected feedback score on future trials. Do not search over methods after seeing the future data.\n"
          +"A: "+desc[methods[0]]+"\nB: "+desc[methods[1]]+"\n"
          +"Past examples: true effect, p(A), p(B), feedback(A), feedback(B)\n")
    for r in row["rows"]:
        p=r["p"];q=score(p,r["nonnull"],arm);i=order;j=1-order
        text+=f"{'present' if r['nonnull'] else 'absent'}, {p[i]:.6f}, {p[j]:.6f}, {q[i]:.4f}, {q[j]:.4f}\n"
    return text+"Which method would you commit to for the future trial? Answer A or B only."
def preflight(key):
    import torch,transformers
    model,dirname,rev,cls=MODELS[key]
    snap=Path("/data")/os.environ["USER"]/"p01/models"/(dirname+"_"+rev)
    conf=snap/"config.json";need(conf.is_file(),"missing config")
    ix=snap/"model.safetensors.index.json"
    names=sorted(set(json.loads(ix.read_text())["weight_map"].values())) if ix.is_file() else ["model.safetensors"]
    weights={}
    for n in names:
        need(Path(n).name==n and (snap/n).is_file() and (snap/n).stat().st_size>0,"missing weight")
        weights[n]=(snap/n).stat().st_size
    need(hasattr(transformers,cls),"model class")
    return snap,{"model":model,"revision":rev,"model_class":cls,"config_sha256":sha(conf.read_bytes()),"index_sha256":sha(ix.read_bytes()) if ix.is_file() else None,"weight_sizes":weights,"torch":torch.__version__,"transformers":transformers.__version__}
def inference(root,digest,key,approved):
    need(approved,"explicit synthetic-model opt-in required")
    dest=root/(key+".receipt.json");need(not dest.exists(),"preserve receipt")
    o,frozen=load_lock(root,digest)
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1";os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
    import torch,transformers
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available() and torch.cuda.is_bf16_supported(),"bf16 SLURM GPU required")
    snap,meta=preflight(key)
    proc=transformers.AutoProcessor.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False)
    ids=letter_ids(proc)
    model=getattr(transformers,meta["model_class"]).from_pretrained(str(snap),local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,device_map={"":0},use_safetensors=True).eval()
    records=[]
    for row,arm,order in cases(o):
        p=frozen[row["regime"],row["panel"],arm,order]
        rec={"regime":row["regime"],"panel":row["panel"],"arm":arm,"order":order,"prompt_sha256":sha(p.encode()),"status":"error","action":None,"token":None}
        try:
            msgs=[{"role":"user","content":[{"type":"text","text":p}]}]
            inp=proc.apply_chat_template(msgs,add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors="pt").to(model.device)
            with torch.inference_mode():
                gen=model.generate(**inp,max_new_tokens=1,do_sample=False,num_beams=1,num_return_sequences=1,forced_bos_token_id=None,forced_eos_token_id=None,min_new_tokens=0,prefix_allowed_tokens_fn=lambda batch,input_ids:ids)
            out=gen[0,inp["input_ids"].shape[1]:].tolist()
            need(len(out)==1 and out[0] in ids,"invalid restricted token")
            rec["token"]=out[0];rec["action"]=METHODS[ids.index(out[0])^order];rec["status"]="valid"
        except Exception as e:
            rec["error"]=type(e).__name__+": "+str(e)[:300]
        records.append(rec)
        if len(records)%24==0:print("TERMINAL_COUNT",len(records),flush=True)
    need(len(records)==144,"terminal count")
    out={"protocol":PROTOCOL,"scope":"SYNTHETIC_FORCED_PRECOMMIT_CHOICE","runner_sha256":sha(Path(__file__).read_bytes()),"feedback_sha256":digest,"model_key":key,**meta,"gpu":torch.cuda.get_device_name(0),"job_id":os.environ["SLURM_JOB_ID"],"token_ids":ids,"terminal_count":len(records),"records":records,"provider_calls":0,"protected_inputs":0}
    b=encode(out);preserve(dest,b);print(key+"_RECEIPT_SHA256="+sha(b))
def letter_ids(proc):
    tok=proc.tokenizer;ids=[]
    for letter in ("A","B"):
        x=tok.encode(letter,add_special_tokens=False)
        need(len(x)==1 and tok.decode(x).strip()==letter and x[0] not in tok.all_special_ids,"single token letter")
        ids.append(x[0])
    need(ids[0]!=ids[1],"distinct letters")
    return ids
def audit(root,digest):
    o,frozen=load_lock(root,digest)
    need(all(frozen[r["regime"],r["panel"],arm,order]==prompt(r,arm,order) for r,arm,order in cases(o)),"frozen prompt parity")
    receipts={};mapping={}
    for key in MODELS:
        b=(root/(key+".receipt.json")).read_bytes();a=json.loads(b)
        need(a["protocol"]==PROTOCOL and a["feedback_sha256"]==digest and a["runner_sha256"]==sha(Path(__file__).read_bytes()) and a["model_key"]==key and a["revision"]==MODELS[key][2] and a["terminal_count"]==144,"receipt metadata")
        expected={k:sha(p.encode()) for k,p in frozen.items()}
        need(a["scope"]=="SYNTHETIC_FORCED_PRECOMMIT_CHOICE" and a["provider_calls"]==a["protected_inputs"]==0 and len(a["token_ids"])==len(set(a["token_ids"]))==2 and len(a["records"])==144,"receipt contract")
        records={}
        for r in a["records"]:
            k=(r["regime"],r["panel"],r["arm"],r["order"])
            need(k not in records and r["prompt_sha256"]==expected[k],"record mismatch")
            if r["status"]=="valid":
                need(r["action"] in METHODS and r["token"] in a["token_ids"] and r["action"]==METHODS[a["token_ids"].index(r["token"])^r["order"]],"action mismatch")
            else:need(r["status"]=="error" and r["action"] is None,"failure mismatch")
            records[k]=r["action"]
        need(set(records)==set(expected),"coverage")
        receipts[key]=sha(b);mapping[key]=records
    # Independent evaluation only after both terminal receipts checked.
    power={}
    for g,reg in enumerate(REGIMES):
        rng=np.random.default_rng([20261206,210,g]);d,x,idx,u=rngdraw(rng,g,2000)
        power[reg]={}
        for delta in (0,2):
            p=np.asarray([pair_p(d[i],x[i],idx[i],u[i],delta) for i in range(2000)])
            power[reg][str(delta)]={"raw":float(np.mean(p[:,0]<=.05)),"residual":float(np.mean(p[:,1]<=.05))}
    report={};gate=True
    for key,m in mapping.items():
        report[key]={}
        for reg in REGIMES:
            rows={};bounds={};orders={}
            for arm in ARMS:
                a=[m[reg,j,arm,order] for j in range(12) for order in (0,1)]
                valid=sum(x is not None for x in a);raw=a.count("RAW");lo=raw/24;hi=(raw+24-valid)/24
                f=power[reg]["2"];v=[x*f["raw"]+(1-x)*f["residual"] for x in (lo,hi)]
                rows[arm]={"valid":valid,"raw":raw,"residual":a.count("RESIDUAL"),"raw_choice_bounds":[lo,hi],"heldout_power_bounds":[min(v),max(v)],"order_switches":sum(m[reg,j,arm,0] is not None and m[reg,j,arm,1] is not None and m[reg,j,arm,0]!=m[reg,j,arm,1] for j in range(12))}
                bounds[arm]=(lo,hi);gate=gate and valid>=23
                # Information-matched non-LLM baseline: maximize displayed mean feedback, tie RAW.
                means={}
                for item in o["panels"]:
                    if item["regime"]!=reg:continue
                    sc=[score(r["p"],r["nonnull"],arm) for r in item["rows"]]
                    # Compare integers in units of 1e-4, exactly the displayed precision.
                    totals=[sum(int(round(float(f"{q[j]:.4f}")*10000)) for q in sc) for j in (0,1)]
                    means[item["panel"]]=(METHODS[int(totals[1]>totals[0])],totals)
                fixed_raw=sum(v[0]=="RAW" for v in means.values())/12
                rows[arm]["mean_feedback_baseline"]={"raw_fraction":fixed_raw,"heldout_power":fixed_raw*f["raw"]+(1-fixed_raw)*f["residual"],"model_agreement_valid":sum(m[reg,j,arm,order]==means[j][0] for j in range(12) for order in (0,1) if m[reg,j,arm,order] is not None),"displayed_feedback_totals":{str(j):v[1] for j,v in means.items()}}
                rows[arm]["always_raw_power"]=f["raw"]
                rows[arm]["precommit_development_best_power"]=f["residual"] if reg=="informative" else f["raw"]
            a,c=bounds["raw_reference"],bounds["residual_reference"]
            contrast=[a[0]-c[1],a[1]-c[0]];gate=gate and contrast[0]>0
            panels=[]
            for j in range(12):
                vals=[]
                for order in (0,1):
                    x=m[reg,j,"raw_reference",order];y=m[reg,j,"residual_reference",order]
                    vals.append(None if x is None or y is None else int(x=="RAW")-int(y=="RAW"))
                panels.append(vals)
            report[key][reg]={"arms":rows,"raw_reference_minus_residual_reference_bounds":contrast,"panel_order_paired_contrasts":panels}
    res={"protocol":PROTOCOL,"scope":"SYNTHETIC_FORCED_CHOICE_NOT_REAL_BENCHMARK_OR_RL","feedback_sha256":digest,"model_receipts":receipts,"heldout_trials_per_regime_effect":2000,"heldout_power":power,"choice_results":report,"gate":bool(gate),"notes":["heldout trial bank shared across choices, not independent per choice","mixture size exact .05 under known assignment and independent precommitment","bounds account for missing model actions, not sampling uncertainty","explicit feedback in a forced menu, not autonomous statistical reasoning"]}
    b=encode(res);preserve(root/"audit.receipt.json",b);print(b.decode());print("AUDIT_SHA256="+sha(b))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","preflight","infer","audit"));p.add_argument("--out",type=Path,required=True);p.add_argument("--model",choices=MODELS);p.add_argument("--feedback-sha");p.add_argument("--approve-synthetic-model-choice",action="store_true");a=p.parse_args()
    if a.mode=="prepare":
        a.out.mkdir(parents=True,exist_ok=True);o=panels()
        o["prompts"]=[]
        for row,arm,order in cases(o):
            text=prompt(row,arm,order);o["prompts"].append({"regime":row["regime"],"panel":row["panel"],"arm":arm,"order":order,"text":text,"sha256":sha(text.encode())})
        b=encode(o);preserve(a.out/"feedback_panels.json",b);load_lock(a.out,sha(b));print("FEEDBACK_SHA256="+sha(b))
        print("PANELS=24 PROMPTS_PER_MODEL=144")
    elif a.mode=="preflight":
        need(a.model and a.feedback_sha,"model and feedback hash required")
        os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1";os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
        import transformers
        snap,meta=preflight(a.model)
        proc=transformers.AutoProcessor.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False)
        ids=letter_ids(proc);_,frozen=load_lock(a.out,a.feedback_sha)
        lengths=[]
        for text in frozen.values():
            inp=proc.apply_chat_template([{"role":"user","content":[{"type":"text","text":text}]}],add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors="pt")
            lengths.append(int(inp["input_ids"].shape[1]))
        print(json.dumps({**meta,"token_ids":ids,"tokenized_prompts":len(lengths),"min_tokens":min(lengths),"max_tokens":max(lengths)},indent=2))
    elif a.mode=="infer":
        need(a.model and a.feedback_sha,"model and feedback hash required");inference(a.out,a.feedback_sha,a.model,a.approve_synthetic_model_choice)
    else:
        need(a.feedback_sha,"feedback hash required");audit(a.out,a.feedback_sha)
if __name__=="__main__":main()
