"""Separate archived extension and final-bank sensitivity. No external programs."""
import csv,gzip,hashlib,importlib.util,json,math,sys,urllib.request
from collections import Counter,defaultdict
from pathlib import Path
BASE_RECEIPT="a935a5bbd5ef2e1a2e08f4fae1be83e0cb0402fb0dbf004888f6b67461c3d693"
BASE_RUNNER="3c46b8135f6c060cbd0a207fa346bc0005d60128a06698e9589b84960a7b72e3"
BANK_BLOB="8f83ced25d7f74b5aebe0b31e1a06fd39eab2850"
BANK_SIZE=18641090
ARCHIVE_SHA="004405482138d3596a914d3ee7e186c284ebac00968fcaea20e447141a9e0f83"
PROTOCOL="ce236fd4998d3a068592c28ecaadec2f55b1046c"
REV="c96aaefc2efb3a55d8d74d6157e96129b4a57309"
def need(c,m):
    if not c:raise RuntimeError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bank(root):
    p=root/"open_ended_luna.bank_pvalues.csv.gz"
    def verify(p):
        need(p.stat().st_size==BANK_SIZE,"bank size")
        h=hashlib.sha1(b"blob "+str(BANK_SIZE).encode()+b"\0")
        with p.open("rb") as f:
            for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
        need(h.hexdigest()==BANK_BLOB,"bank blob")
    if not p.exists():
        t=p.with_suffix(".partial");need(not t.exists(),"partial bank retained")
        url="https://raw.githubusercontent.com/Davidvandijcke/inference_after_coding_agents_replication/"+REV+"/data/intermediate/02_open_ended/bank_pvalues.csv.gz"
        with urllib.request.urlopen(url,timeout=120) as f,t.open("xb") as out:
            total=0
            for b in iter(lambda:f.read(1024*1024),b""):
                total+=len(b);need(total<=BANK_SIZE,"oversize");out.write(b)
        verify(t);t.rename(p)
    verify(p);return p
def main(root,base_script):
    need(sha(base_script)==BASE_RUNNER,"base runner integrity")
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location("pinned_base",base_script)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    mod.selftest()
    p=root/"selective_replay_transfer.receipt.json";need(sha(p)==BASE_RECEIPT,"base receipt")
    prior=json.loads(p.read_bytes());u={r["slot"]:r["u"] for r in prior["rows"] if r["u"] is not None}
    need(len(u)==99,"originals")
    arch=root/"open_ended_luna.sessions.jsonl.gz";need(sha(arch)==ARCHIVE_SHA,"archive")
    chosen={};ids={}
    with gzip.open(arch,"rt",encoding="utf-8") as f:
        for line in f:
            r=json.loads(line)
            if r["role"]!="replay":continue
            sid=r["session_id"];slot=int(r["slot"]);c=r["component"];st=r["stratum"];j=int(r["bank_index"])
            k=(slot,c,st,j);need(slot in u and c in ("base","ext1") and st in ("tail","body"),"replay key")
            need(sid not in ids or ids[sid]==k,"session identity");ids[sid]=k
            if r["sink"]!="results":continue
            v=r["ref_p"];need(isinstance(v,(float,int)) and math.isfinite(v) and 0<=v<=1 and ((v<=u[slot])==(st=="tail")),"stratum")
            match=r["model_null_match"];need(match is None or type(match) is bool,"match")
            rank=(match is not None,(r["file"],r["line"]))
            if sid not in chosen or rank>=chosen[sid][0]:chosen[sid]=(rank,k,match,v,str(r.get("route","UNKNOWN")))
    draws={};counts=defaultdict(Counter);routes=defaultdict(Counter);classified_routes=defaultdict(Counter)
    for _,(rank,k,match,v,route) in chosen.items():
        s,c,st,j=k;idx=(s,j)
        need(idx not in draws,"duplicate or overlapping chosen bank index")
        draws[idx]=v
        x=counts[s,c,st];x["attempted"]+=1;x["match"]+=match is True;x["missing"]+=match is None
        routes[c][route]+=1
        if match is not None:classified_routes[c][route]+=1
    need(len(draws)==63163,"chosen coverage")
    for c,n in (("base",23729),("ext1",39434)):
        need(sum(routes[c].values())==n,"component size")
    bp=bank(root);seen_draws=set();sizes=defaultdict(Counter)
    # Check uniqueness within all bank slots using compact index sets, not raw data.
    seen=defaultdict(set)
    with gzip.open(bp,"rt",encoding="utf-8",newline="") as f:
        rd=csv.reader(f);need(next(rd)==["slot","bank_index","p_value"],"bank header")
        for s,j,p in rd:
            s,j=int(s),int(j);need(s in u and j>=0 and j not in seen[s],"bank identity");seen[s].add(j)
            x=sizes[s];x["total"]+=1
            v=float(p) if p else None
            if v is not None:
                need(math.isfinite(v) and 0<=v<=1,"bank p")
                x["valid"]+=1;x["tail"]+=v<=u[s]
            if (s,j) in draws:
                need(v==draws[s,j],"bank mismatch");seen_draws.add((s,j))
    need(len(seen_draws)==len(draws) and set(sizes)==set(u),"bank coverage")
    need(all(min(v)==0 and max(v)+1==len(v) for v in seen.values()),"noncontiguous bank")
    del seen
    rows=[]
    for r in prior["rows"]:
        s=r["slot"];v=r["u"];rec={"slot":s,"u":v,"base_familywise":r["intervals"]["familywise"],"extension":{}}
        if v is None:
            for mode in ("nominal_weight","bank_weight"):
                rec["extension"][mode]={k:{"bounds":[0.,1.],"raw":"UNKNOWN","strict":"UNKNOWN","decision":"UNKNOWN"} for k in ("per_original","familywise")}
        else:
            def get(st):
                x=counts[s,"ext1",st];return [x["attempted"],x["match"],x["missing"]]
            t,b=get("tail"),get("body");x=sizes[s]
            need(x["valid"]>0,"empty bank")
            w=x["tail"]/x["valid"]
            rec.update(tail=t,body=b,bank=dict(x),bank_weight=w,weight_ratio=w/v if v>0 else None)
            for mode,mass in (("nominal_weight",v),("bank_weight",w)):
                rec["extension"][mode]={}
                for k,gamma in (("per_original",.05),("familywise",.05/99)):
                    bound=mod.interval(mass,t,b,gamma)
                    rec["extension"][mode][k]={"bounds":bound,**mod.classify(v,bound)}
        rows.append(rec)
    summary={mode:{k:{name:dict(Counter(r["extension"][mode][k][name] for r in rows)) for name in ("raw","strict","decision")} for k in ("per_original","familywise")} for mode in ("nominal_weight","bank_weight")}
    flagged=[r for r in rows if r["base_familywise"]["raw"]=="FAIL"]
    need(len(flagged)==3,"base flagged count")
    def corroborated(mode):
        return sum(r["extension"][mode]["familywise"]["raw"]=="FAIL" and r["extension"][mode]["familywise"]["decision"]==r["base_familywise"]["decision"] for r in flagged)
    ratios=sorted(r["weight_ratio"] for r in rows if r.get("weight_ratio") is not None)
    out={"scope":"EXTENSION_ONLY_AND_FINAL_BANK_SENSITIVITY_NOT_INDEPENDENT_SCIENCE","protocol":PROTOCOL,"base_receipt":BASE_RECEIPT,"runner_sha256":sha(Path(__file__)),"bank_sha256":sha(bp),"bank_blob":BANK_BLOB,"bank_rows":sum(x["total"] for x in sizes.values()),"matched_draws":len(seen_draws),"overlapping_chosen_bank_indices":0,"routes":{k:dict(v) for k,v in routes.items()},"classified_routes":{k:dict(v) for k,v in classified_routes.items()},"summaries":summary,"base_flagged_corroborated":{k:corroborated(k) for k in ("nominal_weight","bank_weight")},"base_flagged":flagged,"bank_weight_ratio":{"min":min(ratios),"median":ratios[len(ratios)//2],"max":max(ratios)},"new_model_calls":0,"rows":rows}
    b=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode();dest=root/"selective_replay_extension.receipt.json"
    if dest.exists():need(dest.read_bytes()==b,"existing receipt differs")
    else:
        with dest.open("xb") as f:f.write(b)
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2));print("EXTENSION_SHA256="+sha(dest))
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
