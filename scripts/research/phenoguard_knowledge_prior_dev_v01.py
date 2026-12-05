"""AI-assisted species-only knowledge prior, exposed development screen.
Inference uses names and generic definitions only; scoring opens sealed residuals.
No new model downloads, provider calls, validation data, or agent efficacy claim.
"""
from pathlib import Path
import hashlib,json,math,os,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_claim_local_gemma_v02 as llm
from scripts.research import phenoguard_acquisition_prior_baselines_v02 as base
OUT=base.BASE/"releaf_knowledge_prior_dev_v0.1"
PIN="34d3c234dcc86a8c2ee01c846e84fc21f452fe419a72b7e997b617a86a1dcbee"
need,sha,read,write=base.need,base.sha,base.read,base.write
NAMES={"1":"Maize (Zea mays)","13":"Pea (Pisum sativum)","15":"Squash (Cucurbita)","18":"Potato (Solanum tuberosum)","24":"Common sunflower (Helianthus annuus)","27":"Broad bean (Vicia faba)","29":"Maple-leaf goosefoot (Chenopodium hybridum)","30":"Black-bindweed (Fallopia convolvulus)","32":"Red-root amaranth (Amaranthus retroflexus)","33":"White goosefoot (Chenopodium album)","34":"Thornapple (Datura stramonium)","38":"Creeping thistle (Cirsium arvense)","39":"Field sowthistle (Sonchus arvensis)","66":"Redshank (Persicaria maculosa)","7":"Sugar beet (Beta vulgaris s. vulgaris)","71":"Cornflower (Centaurea cyanus)","72":"Common corncockle (Agrostemma githago)","77":"Ribwort plantain (Plantago lanceolata)","89":"Copse bindweed (Fallopia dumetorum)","94":"Soybean (Glycine max)"}
Q=("count","projected_union_image_fraction")
CFG={"primary":Q[1],"secondary":Q[0],"budget":60,"minimum_per_species":2,"minimum_oracle_fraction":.5,"minimum_gain_advantage":.05,"seed":20261203,"max_new_tokens":192,
 "mapping_source":"https://zenodo.org/records/20116408","model":"google/gemma-3-4b-it",
 "limitations":["Area selected after exposed baseline comparison, before prior generation.","Model pretraining exposure unknown.","Fixed finite-population allocation variance, not confidence interval coverage.","Provisional gate only; TTA and published performance priors not yet tested."]}
def prompt(i):
    return ("Advise a scientist allocating a manual annotation budget before seeing any labels in a new field-image cohort. "
    "A vision instance segmentation model predicts visible leaf count and union of visible leaf masks divided by crop pixel area. "
    "The crop contains a target plant; illumination, growth stage, occlusion, camera distance and model training history are unknown. "
    "Species: "+NAMES[i]+". Using general botanical and computer vision knowledge only, estimate plausible WITHIN-SPECIES standard deviations of signed prediction minus reference errors across crops. "
    "Estimate error variability, not mean error or leaf count itself. Count units are leaves; area units are a fraction of the crop, not physical surface area. "
    "Do not claim experimental evidence or use benchmark-specific scores. These are subjective planning priors. "
    'Return one JSON object only: {"count_sd": positive number from 0.1 to 100, "area_fraction_sd": positive number from 0.0001 to 1}.')
def decode(s):
    s=s.strip();f=chr(96)*3
    if s.startswith(f+"json") and s.endswith(f):s=s[7:-3].strip()
    elif s.startswith(f) and s.endswith(f):s=s[3:-3].strip()
    def unique(pairs):
        d={}
        for k,v in pairs:need(k not in d,"duplicate key");d[k]=v
        return d
    d=json.loads(s,object_pairs_hook=unique)
    need(type(d)==dict and set(d)=={"count_sd","area_fraction_sd"},"schema")
    for k,lo,hi in (("count_sd",.1,100),("area_fraction_sd",.0001,1)):
        v=d[k];need(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi,"invalid prior")
    return d
def selftest():
    need(len(NAMES)==20 and decode('{"count_sd":2,"area_fraction_sd":0.02}')["count_sd"]==2,"fixture")
    for s in ('{"count_sd":0,"area_fraction_sd":0.1}','{"count_sd":2,"count_sd":3,"area_fraction_sd":0.1}','{"count_sd":NaN,"area_fraction_sd":0.1}'):
        try:decode(s)
        except ValueError:pass
        else:raise AssertionError("invalid prior accepted")
    print("KNOWLEDGE_PRIOR_SELFTEST_PASS=true")
def infer():
    import torch,transformers
    from transformers import AutoProcessor,Gemma3ForConditionalGeneration
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available() and torch.cuda.is_bf16_supported(),"GPU runtime")
    need(os.environ.get("HF_HUB_OFFLINE")=="1" and os.environ.get("TRANSFORMERS_OFFLINE")=="1" and not any(os.environ.get(k) for k in ("OPENROUTER_API_KEY","OPENAI_API_KEY","HF_TOKEN","WANDB_API_KEY")),"offline guard")
    need(not OUT.exists(),"preserve previous run")
    snap,files=llm.snapshot(Path("/data")/os.environ["USER"]/"p01/models"/("gemma-3-4b-it_"+llm.REVISION))
    proc=AutoProcessor.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False)
    model=Gemma3ForConditionalGeneration.from_pretrained(str(snap),local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,device_map={"":0},use_safetensors=True).eval()
    torch.manual_seed(CFG["seed"]);OUT.mkdir(mode=0o700)
    prompts={i:prompt(i) for i in sorted(NAMES)}
    write(OUT/"plan.json",{"config":CFG,"script_sha256":sha(Path(__file__)),"prompts":prompts})
    rows=[]
    for i,t in prompts.items():
        row={"species":i,"state":"FAILED","prompt_sha256":hashlib.sha256(t.encode()).hexdigest()}
        try:
            msgs=[{"role":"user","content":[{"type":"text","text":t}]}]
            inp=proc.apply_chat_template(msgs,add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors="pt").to(model.device)
            n=inp["input_ids"].shape[-1]
            with torch.inference_mode():gen=model.generate(**inp,max_new_tokens=CFG["max_new_tokens"],do_sample=False)
            raw=proc.decode(gen[0,n:],skip_special_tokens=True)
            row["raw_response"]=raw;row["prior"]=decode(raw);row["state"]="SUCCEEDED"
        except Exception as e:row.update(error_type=type(e).__name__,error=str(e)[:300])
        rows.append(row);print("PRIOR_SPECIES="+i+" "+row["state"],flush=True)
    write(OUT/"predictions.json",{"rows":rows,"plan_sha256":sha(OUT/"plan.json"),"snapshot_files_sha256":files,"revision":llm.REVISION,"torch":torch.__version__,"transformers":transformers.__version__,"job_id":os.environ["SLURM_JOB_ID"],"reference_residual_reads":0,"provider_calls":0})
    print("KNOWLEDGE_PREDICTIONS_SHA256="+sha(OUT/"predictions.json"))
def score():
    p=json.loads((OUT/"predictions.json").read_text());plan=json.loads((OUT/"plan.json").read_text())
    need(p["plan_sha256"]==sha(OUT/"plan.json") and plan["script_sha256"]==sha(Path(__file__)) and plan["config"]==CFG and plan["prompts"]=={i:prompt(i) for i in sorted(NAMES)} and p["reference_residual_reads"]==0,"plan binding")
    d=read(base.OUT/"receipt.json",PIN);r=read(base.P,base.PIN)
    by={z["species"]:z for z in p["rows"]};species=d["species"]
    need(len(by)==len(p["rows"])==20 and species==sorted(NAMES) and set(by)==set(NAMES),"species inventory")
    ok=all(z["state"]=="SUCCEEDED" and decode(z["raw_response"])==z["prior"] and z["prompt_sha256"]==hashlib.sha256(prompt(i).encode()).hexdigest() for i,z in by.items())
    result={}
    if ok:
        for quantity,key in zip(Q,("count_sd","area_fraction_sd")):
            gold=r["releaf"]["quantities"][quantity]["class2"];sd=np.array(gold["residual_sd"]);N=np.array(gold["population_counts"])
            need((N==5).all() and gold["species"]==species,"strata drift")
            prior=np.array([by[i]["prior"][key] for i in species]);k=base.allocate(prior,N,60);var=base.variance(sd,N,k)
            b=d["results"][quantity];uniform=b["stats"]["uniform"]["oracle_evaluated_exact_design_variance"]
            oracle=b["oracle_gain_minimum_two"];best=b["best_nonoracle"];bestgain=b["stats"][best]["gain_vs_uniform"];gain=1-var/uniform
            criteria={"half_oracle":gain>=.5*oracle,"best_existing_plus_five_pp":gain>=bestgain+.05}
            result[quantity]={"allocation":k.tolist(),"prior_sd":prior.tolist(),"exact_design_variance":var,"gain_vs_uniform":gain,"oracle_gain":oracle,"share_of_oracle":gain/oracle,"best_existing":best,"best_existing_gain":bestgain,"gain_advantage":gain-bestgain,"criteria":criteria,"provisional_gate_pass":all(criteria.values())}
    out={"scope":"EXPOSED_DEVELOPMENT_ONLY","predictions_sha256":sha(OUT/"predictions.json"),"baseline_sha256":PIN,"config":CFG,"parseable":sum(z["state"]=="SUCCEEDED" for z in by.values()),"registered":20,"results":result,"primary_provisional_pass":ok and result[CFG["primary"]]["provisional_gate_pass"],"actual_agent_efficacy":False,"fresh_evaluation":False}
    write(OUT/"score.json",out);print(json.dumps(out,indent=2));print("KNOWLEDGE_SCORE_SHA256="+sha(OUT/"score.json"));print("KNOWLEDGE_PRIOR_COMPLETE=true")
if __name__=="__main__":
    os.umask(0o077);selftest()
    need(len(sys.argv)==2 and sys.argv[1] in ("selftest","infer","score"),"mode")
    if sys.argv[1]=="infer":infer()
    if sys.argv[1]=="score":score()
