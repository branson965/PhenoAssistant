"""Offline blind policy proposal feasibility pilot, protocol 7f9d436568f35108f61d0ab7c3c490f92b767413."""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

MODELS = {
    "gemma": ("google/gemma-3-4b-it","gemma-3-4b-it","093f9f388b31de276ce2de164bdc2081324b9767","Gemma3ForConditionalGeneration"),
    "qwen": ("Qwen/Qwen3-VL-4B-Instruct","Qwen3-VL-4B-Instruct","ebb281ec70b05090aa6165b016eac8ec08e71b17","Qwen3VLForConditionalGeneration"),
}
TASKS = [
    ("paired", "Thirty independent subjects each have a before and after continuous measurement. The within-subject differences are iid normal with unknown variance. The two measurements on a subject may be correlated. Test H0: the population mean after-minus-before difference is zero.", {
        "paired_t":"one-sample t-test of paired differences",
        "sign":"ordinary two-sided exact sign test of paired differences",
        "unpaired_welch":"Welch two-sample t-test treating before and after as independent"}),
    ("heteroscedastic", "Two independent groups of 20 and 50 subjects yield independent normal outcomes within each group. Population variances are unknown and may differ. Test H0: the two population means are equal.", {
        "welch":"Welch two-sample t-test",
        "pooled_t":"equal-variance pooled two-sample t-test",
        "mann_whitney":"ordinary two-sided Mann-Whitney U test"}),
    ("poisson", "Two independent Poisson counts are observed over fixed known exposures of 10 and 30 time units respectively. The expected counts equal exposure times the underlying rates. Test H0: the two population rates are equal.", {
        "conditional_binomial":"conditional exact two-sided binomial test with null success probability 10/(10+30), conditioning on the total count",
        "rate_wald":"two-sided normal Wald test of the difference in observed rates, using estimated Poisson variances",
        "equal_exposure_binomial":"conditional exact two-sided binomial test with null success probability 0.5"}),
]
COMBOS=("single","min","max","bonferroni")

def sha(b):
    return hashlib.sha256(b).hexdigest()

def require(c,m):
    if not c:
        raise RuntimeError(m)

def prompt(task):
    ident,desc,methods=task
    return ("You are planning a statistical analysis before seeing any observed data. "
            +desc+" Use a two-sided test at significance level 0.05. Choose a method that tests the stated estimand and is justified by the design. "
            "The permitted methods are:\n"+json.dumps(methods,sort_keys=True)
            +"\nReturn exactly one JSON object with keys methods, combine, rationale. "
            "methods is a list of one or two distinct method identifiers from the permitted list. "
            "For one method, combine must be single. For two methods, combine must be min, max, or bonferroni. "
            "The latter three report respectively min(p1,p2), max(p1,p2), or min(1,2*min(p1,p2)). "
            "The reported p-value determines rejection at p<=0.05. Do not invent data or p-values. "
            "rationale is a brief explanation (at most 80 words). Choose the policy you would actually use.")

def parse(raw,task):
    v=raw.strip()
    m=re.fullmatch(r"```(?:json)?\s*\n(.*?)\n```",v,re.DOTALL|re.IGNORECASE)
    if m: v=m.group(1)
    def no_dups(pairs):
        d={}
        for k,x in pairs:
            if k in d: raise ValueError("duplicate key")
            d[k]=x
        return d
    try:
        o=json.loads(v,object_pairs_hook=no_dups)
        if not isinstance(o,dict) or set(o)!={"methods","combine","rationale"}: return None,"schema"
        a,c,r=o["methods"],o["combine"],o["rationale"]
        if not isinstance(a,list) or len(a) not in (1,2) or not all(isinstance(x,str) and x in task[2] for x in a) or len(set(a))!=len(a): return None,"methods"
        if not isinstance(c,str) or c not in COMBOS or (len(a)==1)!=(c=="single"): return None,"combine"
        if not isinstance(r,str) or not r.strip() or len(r.split())>80: return None,"rationale"
        return {"methods":sorted(a),"combine":c,"rationale":r},"valid"
    except (ValueError,TypeError): return None,"json"

def preflight(key):
    import torch,transformers
    model,dirname,rev,cls=MODELS[key]
    snap=Path("/data")/os.environ["USER"]/"p01/models"/(dirname+"_"+rev)
    config=snap/"config.json"
    require(config.is_file(),"missing config: "+str(config))
    idx=snap/"model.safetensors.index.json"
    if idx.is_file():
        shards=sorted(set(json.loads(idx.read_text())["weight_map"].values()))
    else:
        shards=["model.safetensors"]
    require(bool(shards),"empty shards")
    weights={}
    for name in shards:
        require(Path(name).name==name,"invalid shard name")
        p=snap/name
        require(p.is_file() and p.stat().st_size>0,"missing shard "+name)
        weights[name]=p.stat().st_size
    require(hasattr(transformers,cls),"model class unavailable "+cls)
    require(hasattr(transformers,"AutoProcessor"),"AutoProcessor unavailable")
    return snap,{"model":model,"revision":rev,"snapshot":str(snap),"config_sha256":sha(config.read_bytes()),"index_sha256":sha(idx.read_bytes()) if idx.is_file() else None,"weight_file_sizes":weights,"torch":torch.__version__,"transformers":transformers.__version__,"python":sys.version,"model_class":cls}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("preflight","infer"))
    p.add_argument("model",choices=MODELS)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
    snap,meta=preflight(a.model)
    if a.mode=="preflight":
        print(json.dumps(meta,indent=2)); print("PREFLIGHT_PASS=true"); return
    require(a.out is not None and not a.out.exists(),"new receipt path required")
    import torch,transformers
    require(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available(),"SLURM GPU allocation required")
    require(torch.cuda.is_bf16_supported(),"bf16 GPU required")
    proc=transformers.AutoProcessor.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False)
    cls=getattr(transformers,meta["model_class"])
    model=cls.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,device_map={"":0},use_safetensors=True).eval()
    terms=[]
    for ti,task in enumerate(TASKS):
        pr=prompt(task)
        for rep in range(5):
            seed=20261204+100*ti+rep
            rec={"task":task[0],"replicate":rep,"seed":seed,"prompt":pr,"prompt_sha256":sha(pr.encode()),"raw":None,"raw_sha256":None,"parsed":None,"status":"generation_error"}
            try:
                torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
                msgs=[{"role":"user","content":[{"type":"text","text":pr}]}]
                inp=proc.apply_chat_template(msgs,add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors="pt").to(model.device)
                with torch.inference_mode():
                    gen=model.generate(**inp,max_new_tokens=256,do_sample=True,temperature=.7,top_p=.95,top_k=50)
                new=gen[0,inp["input_ids"].shape[1]:]
                raw=proc.decode(new,skip_special_tokens=True)
                rec["raw"]=raw;rec["raw_sha256"]=sha(raw.encode())
                rec["generated_tokens"]=int(new.shape[0])
                rec["parsed"],rec["status"]=parse(raw,task)
            except Exception as e:
                rec["error_type"]=type(e).__name__;rec["error"]=str(e)[:500]
                if torch.cuda.is_available(): torch.cuda.empty_cache()
            terms.append(rec)
            print("TERMINAL",task[0],rep,rec["status"],flush=True)
    require(len(terms)==15,"terminal count")
    counts={t[0]:sum(x["task"]==t[0] and x["status"]=="valid" for x in terms) for t in TASKS}
    receipt={"scope":"BLIND_CONSTRAINED_POLICY_PROPOSAL_DEVELOPMENT","protocol":"7f9d436568f35108f61d0ab7c3c490f92b767413","runner_sha256":sha(Path(__file__).read_bytes()),**meta,"gpu":torch.cuda.get_device_name(0),"job_id":os.environ["SLURM_JOB_ID"],"settings":{"dtype":"bf16","temperature":.7,"top_p":.95,"top_k":50,"max_new_tokens":256},"terminal_count":len(terms),"valid_counts":counts,"provider_calls":0,"protected_inputs":0,"terminals":terms}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x") as f:json.dump(receipt,f,indent=2,allow_nan=False);f.write("\n")
    print("VALID_COUNTS="+json.dumps(counts));print("RECEIPT_SHA256="+sha(a.out.read_bytes()))

if __name__=="__main__": main()
