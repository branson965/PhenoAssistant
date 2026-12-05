"""Secondary audit of public archived agent outputs. No model calls or code execution from source."""
import argparse,csv,hashlib,io,json,math,urllib.request
from collections import Counter
from itertools import combinations
from pathlib import Path
from scipy.stats import norm
import scipy
REV="c96aaefc2efb3a55d8d74d6157e96129b4a57309"
PROTOCOL="c93d92bd038397cdf6cd223d946674925eb3466a"
REPO="Davidvandijcke/inference_after_coding_agents_replication"
SOURCES={
"luna":("data/agent_runs/open_ended_luna/originals.csv","24c757dabe0103bd93c6fe0fcfb2a18b67b7cc99",100),
"multi":("data/agent_runs/multi_model_originals/sessions.csv","c0f6af076a73eaf100f1ad48c0e3eac7af3ebe07",300),
"reads":("data/agent_runs/multi_model_originals/blind_reads.csv","b267dff008a4464e16f13f6e0d6117275cbc089b",1320)}
MODELS=("gpt-6-luna","gpt-6.1-sol","claude-sonnet-5-5","claude-opus-5-5")
CORRECTIONS={"BONFERRONI","HOLM","FDR","PERMUTATION","OTHER"}
def need(c,m):
    if not c:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pval(s):
    try:v=float(s)
    except (ValueError,TypeError):return None
    return v if math.isfinite(v) and 0<=v<=1 else None
def z(p):
    return 0.0 if p>=1 else min(float(norm.ppf(1-max(p,2.2e-16)/2)),10.)
def acquire(root):
    data={};manifest={}
    for k,(path,bsha,count) in SOURCES.items():
        cache=root/("source_"+k+".csv")
        if cache.exists():b=cache.read_bytes()
        else:
            url="https://raw.githubusercontent.com/"+REPO+"/"+REV+"/"+path
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PhenoGuard-archived-secondary-audit"}),timeout=90) as f:b=f.read()
        need(blob(b)==bsha,"source hash mismatch "+k)
        if not cache.exists():
            with cache.open("xb") as f:f.write(b)
        r=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline="")))
        need(len(r)==count and all(None not in x for x in r),"source schema/count "+k)
        data[k]=r;manifest[k]={"path":path,"git_blob":bsha,"sha256":sha(b),"rows":count}
    return data,manifest
def audit(d):
    def key(r):return r["model"],int(r["slot"])
    a=d["luna"]+d["multi"];f=[r for r in d["reads"] if r["task"]=="facts" and r["read"]=="1"]
    expected={(m,s) for m in MODELS for s in range(100)}
    lookup={key(r):r for r in f}
    need(len(a)==len(f)==400 and {key(r) for r in a}==set(lookup)==expected,"slot coverage")
    seeds={};rows=[]
    for r in a:
        m,s=key(r);b=lookup[m,s];seed=r["seed"]
        need(s not in seeds or seeds[s]==seed,"seed mismatch");seeds[s]=seed
        u=pval(r["u"])
        usable=(r["usable"]=="TRUE" if m==MODELS[0] else r["status"]=="completed" and bool(r["commit_model"])) and u is not None
        typ=b["own_correction"];p=pval(b["adjusted_p"])
        valid=bool(usable and typ in CORRECTIONS and p is not None and p>=u-1e-12 and b["survives"]==("YES" if p<=.05 else "NO"))
        raw=(u<=.05)==(p<=.05) if valid else None
        dz=abs(z(u)-z(p)) if valid else None
        strict=raw and dz<.5 if valid else None
        proxy=u if usable and typ=="NONE" else p if valid else None
        reason=None if valid or typ=="NONE" else "program" if not usable else "type" if typ not in CORRECTIONS else "missing_numeric" if p is None else "lower_than_u" if p<u-1e-12 else "survives_mismatch"
        rows.append({"model":m,"slot":s,"usable":usable,"u":u if usable else None,"correction":typ,"adjusted":p if valid else None,"valid":valid,"raw":raw,"strict":strict,"dz":dz,"proxy":proxy,"unresolved_reason":reason})
    summaries={}
    for m in (*MODELS,"ALL"):
        a=[r for r in rows if m=="ALL" or r["model"]==m];count=lambda f:sum(bool(f(r)) for r in a)
        n=len(a);nom=count(lambda r:r["u"] is not None and r["u"]>.05);nom_u=count(lambda r:r["u"] is None)
        pro=count(lambda r:r["proxy"] is not None and r["proxy"]>.05);pro_u=count(lambda r:r["proxy"] is None)
        unknown=count(lambda r:r["correction"]!="NONE" and not r["valid"])
        raw=count(lambda r:r["raw"] is False);strict=count(lambda r:r["strict"] is False)
        summaries[m]={"slots":n,"usable":n-nom_u,"nominal_significant":count(lambda r:r["u"] is not None and r["u"]<=.05),"nominal_nonreject":nom,"nominal_nonreject_count_bounds":[nom,nom+nom_u],
          "correction_reported":count(lambda r:r["correction"] not in ("","NONE")),"none":count(lambda r:r["correction"]=="NONE"),"valid_pairs":count(lambda r:r["valid"]),
          "raw_fail":raw,"strict_fail":strict,"nominal_sig_adjusted_nonreject":count(lambda r:r["valid"] and r["u"]<=.05 and r["adjusted"]>.05),
          "possible_unresolved":unknown,"raw_disagreement_count_bounds":[raw,raw+unknown],"strict_disagreement_count_bounds":[strict,strict+unknown],
          "proxy_nonreject":pro,"proxy_reject":n-pro-pro_u,"proxy_unknown":pro_u,"proxy_nonreject_count_bounds":[pro,pro+pro_u],"unresolved_reasons":dict(Counter(r["unresolved_reason"] for r in a if r["unresolved_reason"]))}
    pairs=[]
    for a,b in combinations(MODELS,2):
        x,y=summaries[a],summaries[b]
        def diff(k):return [x[k][0]-y[k][1],x[k][1]-y[k][0]]
        nom=diff("nominal_nonreject_count_bounds");pro=diff("proxy_nonreject_count_bounds")
        # Nominal ordering is fixed for these data; if it were not, do not assert attainable joint reversal.
        certain=nom[0]>0 and pro[1]<0 or nom[1]<0 and pro[0]>0
        possible=nom[0]>0 and pro[0]<0 or nom[1]<0 and pro[1]>0
        label="CERTAIN" if certain else "POSSIBLE_NOT_CERTAIN" if possible else "IMPOSSIBLE" if nom[0]>0 or nom[1]<0 else "UNRESOLVED_NOMINAL_ORDER"
        pairs.append({"a":a,"b":b,"nominal_difference_count_bounds":nom,"proxy_difference_count_bounds":pro,"reversal":label})
    return rows,summaries,pairs
def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args();root=a.root;root.mkdir(parents=True,exist_ok=True)
    data,manifest=acquire(root);rows,summaries,pairs=audit(data)
    receipt={"scope":"ARCHIVED_AGENT_CODE_VS_REPORT_PROXY_NOT_SCIENTIFIC_ADJUDICATION","protocol":PROTOCOL,"source_revision":REV,"source_manifest":manifest,"runner_sha256":sha(Path(__file__).read_bytes()),"scipy":scipy.__version__,"summaries":summaries,"pairs":pairs,"min_distance_strict_threshold":min(abs(r["dz"]-.5) for r in rows if r["valid"]),"model_calls":0,"protected_inputs":0,"benchmark_keys_accessed":0,"rows":rows}
    b=(json.dumps(receipt,indent=2,allow_nan=False)+"\n").encode();out=root/"receipt.json"
    if out.exists():need(out.read_bytes()==b,"preserve existing receipt")
    else:
        with out.open("xb") as f:f.write(b)
    print(json.dumps({k:v for k,v in receipt.items() if k!="rows"},indent=2))
    print("RECEIPT_SHA256="+sha(b))
if __name__=="__main__":main()
