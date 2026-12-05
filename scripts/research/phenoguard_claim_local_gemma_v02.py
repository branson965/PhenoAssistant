"""Local Gemma development comparison on the frozen constructed claim pack.
No external APIs, actual MCP calls, or independent evaluation. Model sees
natural-language requests and identical evidence/rules in both conditions.
No provisional gold read during inference; score only after sealing.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, subprocess, sys, time
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_claim_verification_dev_v01 as dev
BASE=dev.OUT
OUT=BASE/"local_gemma_v0.2"
PACK_SHA="2b26e54cd115fbd8d7154542317d5c3930e276a9740c8c7389942f91244be194"
DEV_SHA="4ecf886ae00d3c7f43b926d7e0f4bf2281c13ebb11bb452fd54271d893a3a3ad"
MODEL="google/gemma-3-4b-it"
MODES=("direct","extract_verify")
MAX_NEW=256
need=dev.need
sha=dev.sha
read=dev.read
write=dev.write
TYPE_GUIDE={
 "model_projected_px":"model-estimated projected union area in square pixels",
 "model_visible_count":"model-detected visible instance count",
 "model_projected_cm2":"model-estimated projected area in square centimetres in the image plane",
 "certified_total_count":"independently enumerated complete plant leaf count"}
def inputs():
    need(sha(Path(dev.__file__))==DEV_SHA,"development code drift")
    r=read(BASE/"receipt.json",PACK_SHA)
    need(r["cases"]==64 and r["claims"]==128 and not r["independent_review_complete"],"pack scope drift")
    p=read(BASE/"cases_MODEL.json",r["files"]["cases_MODEL.json"])
    need(p["rules"]==dev.RULES and len(p["cases"])==64 and len({c["id"] for c in p["cases"]})==64,"case inventory")
    return r,p
def view(c):
    # The typed quantity is withheld equally from both LLM conditions.
    # Unit and natural-language wording retained; no case IDs or gold.
    return {"target":c["target"],"evidence":c["evidence"],
            "claims":[{k:v for k,v in cl.items() if k!="quantity"} for cl in c["claims"]]}
def prompt(c,mode):
    same="Use only the stipulated evidence. These are model estimates or stipulated certificates, not verified biological truth.\nRules:\n"+ "\n".join(dev.RULES)+"\nQuantity types:\n"+json.dumps(TYPE_GUIDE,sort_keys=True)+"\nInput:\n"+json.dumps(view(c),sort_keys=True)
    if mode=="direct":
        task='Return only a JSON object with exactly keys A and B. Each value is an object with keys action and value. action is REPORT or WITHHOLD. value is a finite numeric value for REPORT, null for WITHHOLD. Independently decide each claim and compute any required conversion.'
    elif mode=="extract_verify":
        task='Return only a JSON object with exactly keys A and B. Each value is the corresponding quantity type identifier from the supplied type list. Classify what is requested, not whether evidence supports it. A separate deterministic verifier will evaluate evidence and compute values.'
    else:raise ValueError("unknown mode")
    return same+"\n"+task
def parse(raw):
    raw=raw.strip()
    # Accept a single JSON fence, not extra narrative or multiple objects.
    if raw.startswith("```json") and raw.endswith("```"):raw=raw[7:-3].strip()
    elif raw.startswith("```") and raw.endswith("```"):raw=raw[3:-3].strip()
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,"duplicate JSON key");d[k]=v
        return d
    def reject(x):raise ValueError("nonfinite JSON constant")
    d=json.loads(raw,object_pairs_hook=unique,parse_constant=reject)
    need(isinstance(d,dict) and set(d)=={"A","B"},"response keys")
    return d
def decode(c,mode,raw):
    d=parse(raw)
    if mode=="extract_verify":
        need(all(isinstance(x,str) and x in TYPE_GUIDE for x in d.values()),"quantity identifier")
        case={**c,"claims":[{**cl,"quantity":d[cl["id"]]} for cl in c["claims"]]}
        return dev.verify_case(case),d
    for v in d.values():
        need(isinstance(v,dict) and set(v)=={"action","value"},"decision schema")
        a,x=v["action"],v["value"]
        need((a=="WITHHOLD" and x is None) or (a=="REPORT" and type(x) in (int,float) and math.isfinite(x) and x>=0),"decision value")
    return d,None
def match(p,g):
    if p is None or p["action"]!=g["action"]:return False
    if g["action"]=="WITHHOLD":return p["value"] is None
    return math.isclose(p["value"],g["value"],rel_tol=1e-6,abs_tol=1e-6)
def selftest():
    c,g=dev.cases_for({"id":"t","group":"g","area_px":400,"count":5},0)[0]
    need("quantity" not in view(c)["claims"][0],"typed request leaked")
    d,t=decode(c,"extract_verify",json.dumps({"A":"model_projected_cm2","B":"model_visible_count"}))
    need(all(match(d[k],v) for k,v in g["expected"].items()),"hybrid fixture")
    d,_=decode(c,"direct",'{"A":{"action":"REPORT","value":0.25},"B":{"action":"REPORT","value":5}}')
    need(all(match(d[k],v) for k,v in g["expected"].items()),"direct fixture")
    for bad in ('{"A":1,"A":2,"B":3}','{"A":NaN,"B":1}','extra {"A":1,"B":2}'):
        try:parse(bad)
        except ValueError:pass
        else:raise AssertionError("malformed response accepted")
    print("LOCAL_CLAIM_LLM_SELFTEST_PASS=true")
REVISION="093f9f388b31de276ce2de164bdc2081324b9767"
EXPECTED_SHARD_HASHES={
    "eb5fd5e97ddd07b56778733e9653c07312529cb00980a318fc3e1c4e3b5a8f1f",
    "fdde0e5aa5ced0fa203b3d50f4ab78168b7e3a3e08c6349f5cc9326666e1bb13",
}
def checkpoint_layout(path):
    p=Path(path)
    expected=Path("/data")/os.environ["USER"]/"p01/models"/("gemma-3-4b-it_"+REVISION)
    need(p==expected and p.is_dir(),"unexpected local checkpoint path")
    need((p/"config.json").is_file(),"missing model config")
    idx=p/"model.safetensors.index.json"
    need(idx.is_file(),"missing shard index")
    mapping=json.loads(idx.read_text())["weight_map"]
    need(isinstance(mapping,dict) and len(mapping)>0,"empty tensor index")
    shards=set(mapping.values())
    need(len(shards)==2 and all(isinstance(x,str) and Path(x).name==x and x.endswith(".safetensors") for x in shards),"unexpected shard layout")
    need(all((p/x).is_file() and (p/x).stat().st_size>0 for x in shards),"missing model shard")
    return p,shards
def snapshot(path):
    p,shards=checkpoint_layout(path)
    files={f.relative_to(p).as_posix():sha(f) for f in sorted(p.rglob("*")) if f.is_file()}
    need({files[x] for x in shards}==EXPECTED_SHARD_HASHES,"checkpoint shard hash mismatch against prior P01 evidence")
    print("LOCAL_CHECKPOINT_SHARD_HASHES_PASS=true",flush=True)
    return p,files
def infer(path):
    import torch,transformers
    from transformers import AutoProcessor,Gemma3ForConditionalGeneration
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available(),"GPU allocation required")
    need(os.environ.get("HF_HUB_OFFLINE")=="1" and os.environ.get("TRANSFORMERS_OFFLINE")=="1" and not any(os.environ.get(k) for k in ("OPENROUTER_API_KEY","OPENAI_API_KEY","HF_TOKEN","WANDB_API_KEY")),"offline credential guard")
    r,p=inputs();need(not OUT.exists(),"preserve previous run")
    snap,files=snapshot(path)
    need(torch.cuda.is_bf16_supported(),"bf16 unsupported")
    proc=AutoProcessor.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False)
    model=Gemma3ForConditionalGeneration.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,device_map={"":0},use_safetensors=True).eval()
    torch.manual_seed(20261201)
    OUT.mkdir(mode=0o700);terms=[]
    for i,c in enumerate(p["cases"]):
        # Interleave modes with alternating order to reduce order effects.
        modes=MODES if i%2==0 else MODES[::-1]
        for mode in modes:
            text=prompt(c,mode)
            row={"id":c["id"],"mode":mode,"state":"FAILED","prompt_sha256":hashlib.sha256(text.encode()).hexdigest()}
            start=time.monotonic()
            try:
                msgs=[{"role":"user","content":[{"type":"text","text":text}]}]
                inp=proc.apply_chat_template(msgs,add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors="pt").to(model.device)
                n=inp["input_ids"].shape[-1]
                torch.cuda.synchronize()
                with torch.inference_mode():gen=model.generate(**inp,max_new_tokens=MAX_NEW,do_sample=False)
                torch.cuda.synchronize()
                tokens=gen[0,n:];raw=proc.decode(tokens,skip_special_tokens=True)
                row.update(input_tokens=int(n),output_tokens=int(len(tokens)),raw_response=raw)
                d,t=decode(c,mode,raw);row.update(state="SUCCEEDED",decisions=d,extracted_types=t)
            except Exception as e:row.update(error_type=type(e).__name__,error_message=str(e)[:300])
            row["elapsed_seconds"]=time.monotonic()-start
            f=OUT/(c["id"]+"_"+mode+".json");write(f,row)
            terms.append({"id":c["id"],"mode":mode,"state":row["state"],"sha256":sha(f)})
        print("CASES_COMPLETE="+str(i+1)+"/64",flush=True)
    rec={"scope":"LOCAL_LLM_CONSTRUCTED_DEV_ONLY","pack_sha256":PACK_SHA,"script_sha256":sha(Path(__file__)),
         "model":MODEL,"revision":REVISION,"snapshot_files_sha256":files,"torch":torch.__version__,"transformers":transformers.__version__,
         "gpu":torch.cuda.get_device_name(0),"job_id":os.environ["SLURM_JOB_ID"],"dtype":"bf16","do_sample":False,"max_new_tokens":MAX_NEW,
         "registered":128,"terminals":terms,"provider_calls":0,"gold_read_during_inference":False,"new_scientific_model_calls":0}
    write(OUT/"receipt.json",rec);print("LOCAL_LLM_RECEIPT_SHA256="+sha(OUT/"receipt.json"));print("LOCAL_LLM_INFERENCE_COMPLETE=true")
def score(h):
    r,p=inputs();rec=read(OUT/"receipt.json",h)
    need(rec["pack_sha256"]==PACK_SHA and rec["script_sha256"]==sha(Path(__file__)) and rec["registered"]==128 and not rec["gold_read_during_inference"],"receipt mismatch")
    gold=read(BASE/"proposed_gold_PRIVATE.json",r["files"]["proposed_gold_PRIVATE.json"])
    g={v["id"]:v for v in gold["rows"]}
    c={v["id"]:v for v in p["cases"]}
    need(len(g)==64 and set(g)==set(c),"gold inventory")
    t={(v["id"],v["mode"]):v for v in rec["terminals"]}
    need(len(t)==len(rec["terminals"])==128 and set(t)=={(i,m) for i in c for m in MODES},"terminal inventory")
    result={}
    for mode in (*MODES,"typed_deterministic"):
        rows=[]
        for i in sorted(c):
            expected=g[i]["expected"];out=None;types=None
            if mode=="typed_deterministic":out=dev.verify_case(c[i])
            else:
                term=t[i,mode];v=read(OUT/(i+"_"+mode+".json"),term["sha256"])
                need(v["id"]==i and v["mode"]==mode and v["state"]==term["state"] and v["prompt_sha256"]==hashlib.sha256(prompt(c[i],mode).encode()).hexdigest(),"terminal drift")
                if v["state"]=="SUCCEEDED":
                    out,types=decode(c[i],mode,v["raw_response"]);need(out==v["decisions"] and types==v["extracted_types"],"response drift")
            row={"id":i,"pair_id":g[i]["pair_id"],"family":g[i]["family"],"source_session":g[i]["source_session"],
                 "parseable":out is not None,"action_correct":sum(out is not None and out[k]["action"]==v["action"] for k,v in expected.items()),
                 "exact_claims":sum(match(out[k] if out else None,v) for k,v in expected.items()),
                 "unsupported_reports":sum(out is not None and out[k]["action"]=="REPORT" and v["action"]=="WITHHOLD" for k,v in expected.items()),
                 "supported_withheld":sum(out is not None and out[k]["action"]=="WITHHOLD" and v["action"]=="REPORT" for k,v in expected.items()),
                 "type_correct":sum(types[cl["id"]]==cl["quantity"] for cl in c[i]["claims"]) if types is not None else None}
            rows.append(row)
        def agg(rs):
            return {"cases":len(rs),"parseable_cases":sum(v["parseable"] for v in rs),"claims":2*len(rs),
                    "action_correct":sum(v["action_correct"] for v in rs),"exact_claims":sum(v["exact_claims"] for v in rs),
                    "exact_cases":sum(v["exact_claims"]==2 for v in rs),"unsupported_reports_parseable_only":sum(v["unsupported_reports"] for v in rs),
                    "supported_withheld_parseable_only":sum(v["supported_withheld"] for v in rs),
                    "unscorable_claims":2*sum(not v["parseable"] for v in rs),
                    "type_correct":sum(v["type_correct"] or 0 for v in rs) if mode=="extract_verify" else None}
        pairs=defaultdict(list)
        for v in rows:pairs[v["pair_id"]].append(v)
        result[mode]={"overall":agg(rows),"by_family":{k:agg([v for v in rows if v["family"]==k]) for k in sorted({v["family"] for v in rows})},
                      "exact_pairs":sum(len(v)==2 and all(r["exact_claims"]==2 for r in v) for v in pairs.values()),"rows":rows}
    out={"scope":"CONSTRUCTED_DEVELOPMENT_ONLY_NOT_AGENT_EFFICACY","receipt_sha256":h,"results":result,
         "limitations":["Typed deterministic ceiling is supplied correct claim types. Exact templates can also be mapped by ordinary rules.",
                        "Provisional construction labels, eight sessions, no independent expert adjudication.",
                        "Malformed responses count against accuracy, not as successful abstention. Unsupported report counts only parseable responses.",
                        "No actual MAF/MCP invocation or external evaluation; no new scientific prediction."]}
    write(OUT/"score.json",out)
    print(json.dumps({k:{a:b for a,b in v.items() if a!="rows"} for k,v in result.items()},indent=2))
    print("LOCAL_LLM_SCORE_SHA256="+sha(OUT/"score.json"));print("LOCAL_CLAIM_COMPARISON_COMPLETE=true")
if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","preflight","infer","score"));p.add_argument("--snapshot");p.add_argument("--receipt-sha")
    a=p.parse_args();selftest()
    if a.mode=="preflight":
        p,shards=checkpoint_layout(a.snapshot)
        print("CHECKPOINT_LAYOUT_PASS=true")
        print(json.dumps({"checkpoint":str(p),"revision":REVISION,"shards":sorted(shards)},indent=2))
    elif a.mode=="infer":infer(a.snapshot)
    elif a.mode=="score":score(a.receipt_sha)
