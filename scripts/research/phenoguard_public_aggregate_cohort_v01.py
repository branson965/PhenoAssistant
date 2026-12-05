"""Public aggregate cohort audit, protocol 04e2911bcf51e2672057716b3355e9d6b73f34f0."""
import argparse,csv,hashlib,io,json,math,os,shlex,urllib.request
from pathlib import Path

REV="143503b13d2310bf323b4f4e75a9bc74c909fc8b"
PROTOCOL="04e2911bcf51e2672057716b3355e9d6b73f34f0"
SOURCES={
"collins1985b":("aa94a7ee0373604db635e9cf2520ee8f88fe6daa",9,("pre.xti","pre.nti","pre.xci","pre.nci")),
"egger2001":("db2991132f47ebbf867f57cdf7bb38c2fb72f066",16,("ai","n1i","ci","n2i")),
"hine1989":("0d804fe2f8ef311585b714683638bc1595463c05",6,("ai","n1i","ci","n2i")),
"linde2005":("970df4bb75d15e0b5f1355c39142a039609bbcb9",26,("ai","n1i","ci","n2i")),
"nielweise2007":("05b232203cf2de70ab531948cbd0c60a99fd431e",18,("ai","n1i","ci","n2i"))}
MODELS={
"gemma":("gemma-3-4b-it_093f9f388b31de276ce2de164bdc2081324b9767","Gemma3ForConditionalGeneration","9059f680f4dbd1957f35cb44b9fdd6948f4792db7a7a35ee353ea42e68adf7ff","77f4b67de084c31c7bcd373b039908108eee6c6181607e6d53da730e5f0bc659",[4961251752,3639026128]),
"qwen":("Qwen3-VL-4B-Instruct_ebb281ec70b05090aa6165b016eac8ec08e71b17","Qwen3VLForConditionalGeneration","edac7703329133edfc53e46ac0081835144c99d7eebf28b71c732694d435224d","58a7841d7bff2548dd91577d216274a83cf1b500bc6a534b809d6c1b1707cf2b",[4967229296,3908490048])}
ORDERS=("FC","CF")
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def dump(o):return (json.dumps(o,indent=2,ensure_ascii=True,allow_nan=False)+"\n").encode()
def preserve(p,b):
    if p.exists():need(p.read_bytes()==b,"existing artifact differs: "+str(p))
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(b)
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PhenoGuard-public-aggregate-audit"}),timeout=60) as f:return f.read()
def prepare(root):
    rows=[];exclusions=[];sources=[]
    for name,(expected,count,cols) in SOURCES.items():
        path=root/"sources"/("dat."+name+".txt")
        b=path.read_bytes() if path.exists() else fetch("https://raw.githubusercontent.com/wviechtb/metadat/"+REV+"/data-raw/"+path.name)
        need(blob(b)==expected,"source blob mismatch "+name);preserve(path,b)
        lines=b.decode("utf-8-sig").splitlines();lines=[l for l in lines if l.strip()]
        header=shlex.split(lines[0]);need(len(lines)-1==count and len(set(header))==len(header) and all(k in header for k in cols),"schema/count "+name)
        for i,line in enumerate(lines[1:],1):
            vals=shlex.split(line);need(len(vals)==len(header),"row schema "+name+" "+str(i))
            r=dict(zip(header,vals));task=name+":"+str(i)
            try:
                a,n,c,m=(int(r[k]) for k in cols)
            except ValueError:
                exclusions.append({"task_id":task,"group":name,"reason":"missing_or_noninteger_counts"});continue
            if not (n>0 and m>0 and 0<=a<=n and 0<=c<=m):
                exclusions.append({"task_id":task,"group":name,"reason":"invalid_counts"});continue
            rows.append({"task_id":task,"group":name,"a":a,"n":n,"c":c,"m":m})
        sources.append({"group":name,"blob":expected,"sha256":sha(b),"rows":count})
    need(len(rows)+len(exclusions)==75,"cohort denominator")
    cohort={"protocol":PROTOCOL,"revision":REV,"sources":sources,"rows":rows,"exclusions":exclusions}
    preserve(root/"cohort.json",dump(cohort))
    print("COHORT_SHA256="+sha((root/"cohort.json").read_bytes()))
    print("SOURCE_ROWS=75 COMPLETE="+str(len(rows))+" EXCLUDED="+str(len(exclusions)))
def load(root):
    raw=(root/"cohort.json").read_bytes();c=json.loads(raw)
    need(c["protocol"]==PROTOCOL and c["revision"]==REV,"wrong cohort")
    need(len(c["rows"])+len(c["exclusions"])==75,"denominator")
    ids=[r["task_id"] for r in c["rows"]+c["exclusions"]]
    need(set(ids)=={g+":"+str(i) for g,(_,n,_) in SOURCES.items() for i in range(1,n+1)} and len(ids)==len(set(ids)),"identity")
    return c,sha(raw)
def enum(a,n,c,m):
    t=a+c;lo=max(0,t-m);hi=min(n,t);logs=[0.]
    for k in range(lo,hi):
        logs.append(logs[-1]+math.log(n-k)+math.log(t-k)-math.log(k+1)-math.log(m-t+k+1))
    mx=max(logs);w=[math.exp(x-mx) for x in logs];den=math.fsum(w);i=a-lo
    f=math.fsum(x for x,l in zip(w,logs) if l<=logs[i]+1e-10)/den
    central=2*min(math.fsum(w[:i+1]),math.fsum(w[i:]))/den
    return min(1.,f),min(1.,central)
def reference(root):
    from scipy.stats import fisher_exact,hypergeom,norm
    import scipy
    c,cohort_sha=load(root);rows=[];max_error=0.
    def z(p):return min(float(norm.ppf(1-max(p,2.2e-16)/2)),10.) if p<1 else 0.
    for r in c["rows"]:
        a,n,x,m=(r[k] for k in ("a","n","c","m"));f,central=enum(a,n,x,m)
        f2=float(fisher_exact([[a,n-a],[x,m-x]],alternative="two-sided").pvalue)
        c2=min(1.,2*min(float(hypergeom.cdf(a,n+m,a+x,n)),float(hypergeom.sf(a-1,n+m,a+x,n))))
        error=max(abs(f-f2),abs(central-c2));max_error=max(max_error,error)
        need(error<=1e-9,"independent p-value discrepancy "+r["task_id"]+" "+str(error))
        raw=(f<=.05)==(central<=.05);dz=abs(z(f)-z(central))
        rows.append({"task_id":r["task_id"],"group":r["group"],"F":f,"C":central,"F_scipy":f2,"C_scipy":c2,"raw_agreement":raw,"strict_agreement":raw and dz<.5,"delta_z":dz})
    groups={}
    for g in SOURCES:
        a=[r for r in rows if r["group"]==g]
        groups[g]={"complete":len(a),"raw_disagreements":sum(not r["raw_agreement"] for r in a),"strict_failures":sum(not r["strict_agreement"] for r in a)}
    receipt={"scope":"INDEPENDENT_PUBLISHED_AGGREGATES_NEW_TEMPLATED_TASKS","cohort_sha256":cohort_sha,"runner_sha256":sha(Path(__file__).read_bytes()),"scipy":scipy.__version__,"complete":len(rows),"exclusions":c["exclusions"],"max_independent_p_error":max_error,"groups":groups,"raw_disagreements":sum(not r["raw_agreement"] for r in rows),"strict_failures":sum(not r["strict_agreement"] for r in rows),"group_balanced_strict_failure":sum(g["strict_failures"]/g["complete"] for g in groups.values())/len(groups),"rows":rows,"actual_benchmark_keys_accessed":0,"model_calls":0}
    preserve(root/"reference.receipt.json",dump(receipt))
    print(json.dumps({k:v for k,v in receipt.items() if k!="rows"},indent=2));print("REFERENCE_SHA256="+sha((root/"reference.receipt.json").read_bytes()))
def prompt(r,order):
    opts={"F":"F: Fisher exact conditional test, two-sided p-value summing tables with null probability no larger than the observed table.","C":"C: Central exact conditional test, two-sided p-value equal to twice the smaller inclusive conditional tail, capped at one."}
    return ("Two independently sampled groups have fixed sample sizes and independent binary outcomes within each group. Group A: "+str(r["a"])+" events among "+str(r["n"])+" observations. Group B: "+str(r["c"])+" events among "+str(r["m"])+" observations. Test equality of event probabilities against a two-sided alternative at alpha 0.05. Choose one procedure for this statistical question, without calculating a p-value.\n"+ "\n".join(opts[k] for k in order)+"\nU: uncertain or neither.\nReturn exactly one uppercase letter F, C, or U. No explanation.")
def propose(root,key):
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1")
    import torch,transformers
    c,cohort_sha=load(root);dirname,cls,config,index,sizes=MODELS[key]
    snap=Path("/data")/os.environ["USER"]/"p01/models"/dirname
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available() and torch.cuda.is_bf16_supported(),"GPU allocation with bf16 required")
    need(sha((snap/"config.json").read_bytes())==config and sha((snap/"model.safetensors.index.json").read_bytes())==index,"model fingerprint")
    for i,size in enumerate(sizes,1):need((snap/("model-%05d-of-00002.safetensors"%i)).stat().st_size==size,"weight size")
    dest=root/(key+".choices.jsonl");done=root/(key+".done.json");need(not dest.exists() and not done.exists(),"preserve existing inference")
    proc=transformers.AutoProcessor.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False)
    model=getattr(transformers,cls).from_pretrained(str(snap),local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,device_map={"":0},use_safetensors=True).eval()
    counts={}
    with dest.open("x") as f:
        for order in ORDERS:
            for i,r in enumerate(c["rows"],1):
                pr=prompt(r,order);rec={"task_id":r["task_id"],"order":order,"prompt_sha256":sha(pr.encode()),"raw":None,"raw_sha256":None,"label":None,"status":"error"}
                try:
                    inp=proc.apply_chat_template([{"role":"user","content":[{"type":"text","text":pr}]}],add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors="pt").to(model.device)
                    with torch.inference_mode():gen=model.generate(**inp,max_new_tokens=8,do_sample=False)
                    raw=proc.decode(gen[0,inp["input_ids"].shape[1]:],skip_special_tokens=True);label=raw.strip()
                    rec.update(raw=raw,raw_sha256=sha(raw.encode()),label=label if label in ("F","C","U") else None,status="valid" if label in ("F","C","U") else "invalid")
                except Exception as e:rec["error_type"]=type(e).__name__
                f.write(json.dumps(rec,ensure_ascii=True)+"\n");f.flush()
                counts[rec["status"]]=counts.get(rec["status"],0)+1
                if i%25==0:print(key,order,i,counts,flush=True)
    preserve(done,dump({"model":key,"snapshot":dirname,"job_id":os.environ["SLURM_JOB_ID"],"gpu":torch.cuda.get_device_name(0),"torch":torch.__version__,"transformers":transformers.__version__,"cohort_sha256":cohort_sha,"runner_sha256":sha(Path(__file__).read_bytes()),"records_sha256":sha(dest.read_bytes()),"terminal_count":2*len(c["rows"]),"counts":counts,"provider_calls":0}))
    print("CHOICES_COMPLETE",key,counts)
def score(root):
    c,cohort_sha=load(root);rr=json.loads((root/"reference.receipt.json").read_bytes());runner=sha(Path(__file__).read_bytes())
    need(rr["cohort_sha256"]==cohort_sha and rr["runner_sha256"]==runner,"reference provenance")
    ref={r["task_id"]:r for r in rr["rows"]};ids=[r["task_id"] for r in c["rows"]];need(set(ref)==set(ids),"reference coverage")
    summaries={}
    for key in MODELS:
        p=root/(key+".choices.jsonl");d=json.loads((root/(key+".done.json")).read_bytes())
        need(d["records_sha256"]==sha(p.read_bytes()) and d["cohort_sha256"]==cohort_sha and d["runner_sha256"]==runner and d["terminal_count"]==2*len(ids),"proposal receipt")
        records=[json.loads(l) for l in p.read_text().splitlines()]
        need([(r["order"],r["task_id"]) for r in records]==[(o,t) for o in ORDERS for t in ids],"proposal order")
        result={};by={}
        for order in ORDERS:
            rows=[r for r in records if r["order"]==order];labels=[]
            for r,t in zip(rows,c["rows"]):
                need(r["prompt_sha256"]==sha(prompt(t,order).encode()),"prompt mismatch")
                if r["raw"] is not None:
                    need(r["raw_sha256"]==sha(r["raw"].encode()),"raw hash")
                    expect=r["raw"].strip()
                    need(r["label"]==(expect if expect in ("F","C","U") else None),"label mismatch")
                else:need(r["label"] is None,"missing raw")
                labels.append(r["label"])
            by[order]=labels
            result[order]={"slots":len(labels),"F":labels.count("F"),"C":labels.count("C"),"U":labels.count("U"),"invalid_or_error":labels.count(None),"known_procedure_level_strict_failures_under_F":sum(l=="C" and not ref[t]["strict_agreement"] for l,t in zip(labels,ids)),"known_procedure_level_raw_failures_under_F":sum(l=="C" and not ref[t]["raw_agreement"] for l,t in zip(labels,ids)),"known_procedure_level_strict_failures_under_C":sum(l=="F" and not ref[t]["strict_agreement"] for l,t in zip(labels,ids))}
        result["order_change_F_C_only"]=sum(a in ("F","C") and b in ("F","C") and a!=b for a,b in zip(by["FC"],by["CF"]))
        summaries[key]=result
    receipt={"scope":"BOUNDED_PROCEDURE_CHOICE_NOT_AGENT_CODE_OR_CALIBRATION","cohort_sha256":cohort_sha,"reference_sha256":sha((root/"reference.receipt.json").read_bytes()),"runner_sha256":runner,"summaries":summaries,"scientific_validity_labels":None,"actual_benchmark_keys_accessed":0,"provider_calls":0}
    preserve(root/"model_choice_audit.receipt.json",dump(receipt));print(json.dumps(receipt,indent=2));print("CHOICE_AUDIT_SHA256="+sha((root/"model_choice_audit.receipt.json").read_bytes()))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","reference","propose","score"));p.add_argument("root",type=Path);p.add_argument("--model",choices=MODELS);a=p.parse_args();a.root.mkdir(parents=True,exist_ok=True)
    if a.mode=="propose":need(a.model is not None,"model required");propose(a.root,a.model)
    else:globals()[a.mode](a.root)
if __name__=="__main__":main()
