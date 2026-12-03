"""Public metadata-only source feasibility. AI-assisted research.
Never downloads datasets, annotations, images, checkpoints or executes remote code.
No new experimental or evaluation release. Explicit source errors retained.
"""
import hashlib,json,os,re,sys,time,urllib.request,urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/_staging/phenoguard_paired_source_inventory_v0.1"
FIG={"maize_count":13056512,"maize_tip":13056524,"sorghum_count":13056548,"sorghum_tip":13056527}
HF="MrigLabIITRopar/GroMo25"
REV="37272bd86d70de65e1af4603ccd70854dd30bf0c"
MAX_BYTES=4*1024*1024
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    with p.open("x") as f:json.dump(v,f,indent=2,allow_nan=False);f.write("\n")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("redirect blocked")
OPENER=urllib.request.build_opener(NoRedirect())
def fetch(url,name):
    u=urllib.parse.urlsplit(url)
    need(u.scheme=="https" and u.hostname in ("api.figshare.com","huggingface.co") and not u.username,"host allowlist")
    need((u.hostname=="api.figshare.com" and re.fullmatch(r"/v2/articles/\d+/versions/1",u.path)) or
         (u.hostname=="huggingface.co" and u.path.startswith("/api/datasets/"+HF+"/tree/"+REV)) or
         (u.hostname=="huggingface.co" and u.path=="/api/datasets/"+HF+"/revision/"+REV),"metadata path only")
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"PhenoGuard-academic-metadata-inventory/1.0"})
    with OPENER.open(req,timeout=40) as r:
        need("json" in r.headers.get("Content-Type","").lower(),"not JSON metadata")
        b=r.read(MAX_BYTES+1);need(len(b)<=MAX_BYTES,"metadata cap")
    d=json.loads(b)
    dest=OUT/(name+".json")
    write(dest,{"url":url,"payload":d,"response_sha256":hashlib.sha256(b).hexdigest()})
    return d
def fig(name,ident):
    d=fetch("https://api.figshare.com/v2/articles/"+str(ident)+"/versions/1",name)
    need(d["id"]==ident and d["version"]==1,"article revision mismatch")
    files=[]
    for f in d.get("files",[]):
        files.append({k:f.get(k) for k in ("id","name","size","computed_md5","supplied_md5","downloadUrl","is_link_only")})
    return {"state":"METADATA_RETRIEVED","title":d.get("title"),"doi":d.get("doi"),"license":d.get("license"),
       "description":d.get("description"),"files":files,"total_bytes":sum(f["size"] or 0 for f in files),
       "standalone_tabular_candidates":[f["name"] for f in files if re.search(r"\.(csv|tsv|txt|json|xlsx|xml)$",f["name"] or "",re.I)],
       "reference_linkage_verified":False,"model_training_independence_verified":False}
def hf():
    d=fetch("https://huggingface.co/api/datasets/"+HF+"/revision/"+REV,"gromo_revision")
    need(d.get("sha")==REV,"HF revision mismatch")
    root="https://huggingface.co/api/datasets/"+HF+"/tree/"+REV
    tree=fetch(root+"?recursive=false","gromo_root")
    need(isinstance(tree,list),"tree schema")
    crops={}
    for c in ("mustard","okra","radish","wheat"):
        if not any(x.get("path")==c and x.get("type")=="directory" for x in tree):
            crops[c]={"state":"MISSING_ROOT_CROP"};continue
        t=fetch(root+"/"+c+"?recursive=false","gromo_"+c)
        plants=sorted(x["path"] for x in t if x.get("type")=="directory" and re.fullmatch(re.escape(c)+r"/p\d+",x.get("path","")))
        crops[c]={"state":"DIRECTORY_METADATA_ONLY","plant_directories":plants,"n_plant_directories":len(plants)}
    card=d.get("cardData") or {}
    return {"state":"METADATA_RETRIEVED","revision":REV,"license":card.get("license"),
        "root_entries":[{"path":x.get("path"),"type":x.get("type"),"size":x.get("size")} for x in tree],
        "crops":crops,"directory_count_not_verified_biological_n":sum(v.get("n_plant_directories",0) for v in crops.values()),
        "tree_pagination_not_checked":True,"split_independence_verified":False,"reference_semantics_verified":False}
def main():
    os.umask(0o077)
    need(not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY","WANDB_API_KEY")),"credential guard")
    need(not OUT.exists(),"preserve prior metadata snapshot")
    OUT.mkdir(mode=0o700)
    result={}
    for name,ident in FIG.items():
        try:result[name]=fig(name,ident)
        except Exception as e:result[name]={"state":"METADATA_UNAVAILABLE","error":type(e).__name__+": "+str(e)[:300]}
    try:result["gromo25"]=hf()
    except Exception as e:result["gromo25"]={"state":"METADATA_UNAVAILABLE","error":type(e).__name__+": "+str(e)[:300]}
    r={"scope":"PUBLIC_METADATA_ONLY","script_sha256":sha(Path(__file__)),"sources":result,
       "metadata_file_sha256":{p.name:sha(p) for p in sorted(OUT.glob("*.json"))},
       "image_payload_reads":0,"label_payload_reads":0,"model_downloads":0,"gpu_calls":0,
       "protected_local_data_reads":0,"confirmatory_release":False,"novelty_established":False,
       "next_gate":"Verify actual annotation definition, plant identifiers, license and partition independence before any new payload access."}
    write(OUT/"receipt.json",r)
    print(json.dumps(r,indent=2,allow_nan=False))
    print("PAIRED_SOURCE_RECEIPT_SHA256="+sha(OUT/"receipt.json"))
    print("PAIRED_SOURCE_INVENTORY_COMPLETE=true")
if __name__=="__main__":main()
