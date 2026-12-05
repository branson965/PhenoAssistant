"""Secondary archived selective-replay transfer; no external code execution."""
import csv,gzip,hashlib,json,math,sys,urllib.request
from collections import Counter,defaultdict
from pathlib import Path
from scipy.stats import beta,norm
import scipy
REV="c96aaefc2efb3a55d8d74d6157e96129b4a57309"
REPO="Davidvandijcke/inference_after_coding_agents_replication"
PROTOCOL="5447dac0f7364c32d1be934c71039efbb6e4c2e9"
RECEIPT="a402b5751b2b2ca54125b6a99478b0963bf31cd0b43aad86b8d7326268136ff9"
ORIGINALS="73377713eecb93f32223ad8721a6c9d79f34538c478293d44aeaa8069bad8900"
BLOB="592b62217fb22e55c816ffba9170fd6061109da1"
SIZE=35409930
def need(c,m):
    if not c:raise RuntimeError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source(root):
    p=root/"open_ended_luna.sessions.jsonl.gz"
    if not p.exists():
        temp=p.with_suffix(".partial")
        need(not temp.exists(),"partial download retained; inspect before retry")
        url=f"https://raw.githubusercontent.com/{REPO}/{REV}/data/agent_runs/open_ended_luna/sessions.jsonl.gz"
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PhenoGuard-replay-transfer"}),timeout=120) as f,temp.open("xb") as out:
            n=0
            while True:
                b=f.read(1024*1024)
                if not b:break
                n+=len(b);need(n<=SIZE,"oversize");out.write(b)
        verify(temp);temp.rename(p)
    verify(p);return p
def verify(p):
    need(p.stat().st_size==SIZE,"archive size")
    h=hashlib.sha1(b"blob "+str(SIZE).encode()+b"\0")
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    need(h.hexdigest()==BLOB,"archive blob")
def g(u,a1,a0):
    den=u*a1+(1-u)*a0
    return u*a1/den if den>0 else None
def cp(x,n,missing,gamma):
    need(0<=x<=n and 0<=missing<=n-x,"invalid counts")
    if not n:return (0.,1.)
    t=gamma/4
    lo=0. if x==0 else max(0.,float(beta.ppf(t,x,n-x+1))-1e-12)
    k=x+missing
    hi=1. if k==n else min(1.,float(beta.ppf(1-t,k+1,n-k))+1e-12)
    return lo,hi
def interval(u,tail,body,gamma):
    if not 0<u<1 or not tail[0] or not body[0]:return [0.,1.]
    l1,h1=cp(tail[1],tail[0],tail[2],gamma)
    l0,h0=cp(body[1],body[0],body[2],gamma)
    l=g(u,l1,h0);h=g(u,h1,l0)
    return [max(0.,l-1e-12) if l is not None else 0.,min(1.,h+1e-12) if h is not None else 1.]
def z(p):
    return 0. if p>=1 else min(float(norm.ppf(1-max(p,2.2e-16)/2)),10.)
def classify(u,b):
    l,h=b;need(0<=l<=h<=1,"interval")
    same=(u<=.05 and h<=.05) or (u>.05 and l>.05)
    opposite=(u<=.05 and l>.05) or (u>.05 and h<=.05)
    raw="PASS" if same else "FAIL" if opposite else "UNKNOWN"
    zu=z(u);zl,zh=z(l),z(h);mn=max(0.,zh-zu,zu-zl);mx=max(abs(zu-zl),abs(zu-zh))
    strict="FAIL" if opposite or mn>=.5+1e-12 else "PASS" if same and mx<.5-1e-12 else "UNKNOWN"
    return {"raw":raw,"strict":strict,"decision":"REJECT" if h<=.05 else "NONREJECT" if l>.05 else "UNKNOWN"}
def selftest():
    need(abs(g(.01,.5,.5)-.01)<1e-14,"identity")
    need(abs(g(.01,1,0)-1)<1e-14,"boundary")
    need(g(.01,0,0) is None,"zero")
    need(classify(.01,[.1,.9])["strict"]=="FAIL","opposite")
    need(classify(.01,[.01,.01])["strict"]=="PASS","identity score")
    need(classify(.01,[0,1])["strict"]=="UNKNOWN","vacuous")
    need(classify(.4,[.99,1])["strict"]=="FAIL","distance")
    need(interval(.01,(0,0,0),(10,1,0),.05)==[0.,1.],"empty")
    a=interval(.01,(40,20,0),(200,20,0),.05)
    b=interval(.01,(40,20,1),(200,20,1),.05)
    c=interval(.01,(40,20,0),(200,20,0),.05/99)
    need(b[0]<=a[0]<=a[1]<=b[1] and c[0]<=a[0]<=a[1]<=c[1],"uncertainty nesting")
    print("SELFTEST_PASS=true")
def main(root):
    selftest()
    need(sha(root/"receipt.json")==RECEIPT and sha(root/"source_luna.csv")==ORIGINALS,"prior provenance")
    with (root/"source_luna.csv").open(encoding="utf-8-sig",newline="") as f:original=list(csv.DictReader(f))
    need(len(original)==100 and {int(r["slot"]) for r in original}==set(range(100)),"original coverage")
    u={int(r["slot"]):float(r["u"]) for r in original if r["usable"]=="TRUE" and r["u"]}
    need(len(u)==99 and all(math.isfinite(v) and 0<=v<=1 for v in u.values()),"usable")
    chosen={};identity={};line_count=0
    p=source(root)
    with gzip.open(p,"rt",encoding="utf-8") as f:
        for line in f:
            line_count+=1;r=json.loads(line)
            if r["role"]!="replay":continue
            sid=r["session_id"];slot=int(r["slot"]);comp=r["component"];st=r["stratum"]
            need(slot in u and comp in ("base","ext1") and st in ("tail","body"),"replay key")
            k=(slot,comp,st,r["bank_index"])
            need(sid not in identity or identity[sid]==k,"attempt identity");identity[sid]=k
            if r["sink"]!="results":continue
            ref=r["ref_p"];need(isinstance(ref,(int,float)) and math.isfinite(ref) and 0<=ref<=1 and ((ref<=u[slot])==(st=="tail")),"stratum")
            match=r["model_null_match"];need(match is None or type(match) is bool,"match")
            # Equivalent to source's last classified record, else last unclassified.
            order=(r["file"],r["line"]);rank=(match is not None,order)
            prev=chosen.get(sid)
            if prev is None or rank>=prev[0]:chosen[sid]=(rank,k,match)
    need(line_count==64712,"archive line count")
    counts=defaultdict(Counter)
    for _,k,match in chosen.values():
        slot,comp,st,_=k;c=counts[slot,comp,st];c["attempted"]+=1;c["match"]+=match is True;c["missing"]+=match is None
    totals={}
    for comp in ("base","ext1"):
        a=[v for (s,c,t),v in counts.items() if c==comp]
        need({s for s,c,t in counts if c==comp}==set(u),"budget coverage")
        totals[comp]={k:sum(v[k] for v in a) for k in ("attempted","match","missing")}
        totals[comp]["classified"]=totals[comp]["attempted"]-totals[comp]["missing"]
    need(totals["base"]["attempted"]==23729 and totals["base"]["classified"]==23728 and totals["ext1"]["attempted"]==totals["ext1"]["classified"]==39434,"source totals")
    rows=[]
    for s in range(100):
        if s not in u:
            rows.append({"slot":s,"u":None,"point":None,"intervals":{k:{"bounds":[0.,1.],"raw":"UNKNOWN","strict":"UNKNOWN","decision":"UNKNOWN"} for k in ("per_original","familywise")}});continue
        v=u[s]
        def get(st):
            c=counts[s,"base",st];return [c["attempted"],c["match"],c["missing"]]
        t,b=get("tail"),get("body");n1=t[0]-t[2];n0=b[0]-b[2]
        point=g(v,t[1]/n1,b[1]/n0) if 0<v<1 and n1 and n0 and t[1]>0 else None
        iv={}
        for label,gamma in (("per_original",.05),("familywise",.05/99)):
            bound=interval(v,t,b,gamma);iv[label]={"bounds":bound,**classify(v,bound)}
        rows.append({"slot":s,"u":v,"tail_attempted_match_missing":t,"body_attempted_match_missing":b,"point":point,"point_scores":classify(v,[point,point]) if point is not None else None,"intervals":iv})
    summaries={}
    for k in ("per_original","familywise"):
        summaries[k]={name:dict(Counter(r["intervals"][k][name] for r in rows)) for name in ("raw","strict","decision")}
    point_summary={name:dict(Counter(r["point_scores"][name] if r.get("point_scores") else "UNKNOWN" for r in rows)) for name in ("raw","strict","decision")}
    out={"scope":"ARCHIVED_SELECTIVE_REPLAY_COMPARATOR_NOT_SCIENTIFIC_GROUND_TRUTH","protocol":PROTOCOL,"source_revision":REV,"archive_blob":BLOB,"archive_sha256":sha(p),"runner_sha256":sha(Path(__file__)),"prior_receipt":RECEIPT,"scipy":scipy.__version__,"source_lines":line_count,"replay_totals":totals,"originals":100,"usable":99,"nominal_rejections":sum(v<=.05 for v in u.values()),"point_summary":point_summary,"summaries":summaries,"rows":rows,"new_model_calls":0,"external_programs_executed":0,"actual_benchmark_keys_accessed":0,"limitations":["Archived stratum labels verified against recorded p-values, not raw data or bank recomputation.","Base fixed-count binomial approximation conditional on bank and matching; CP intervals do not certify source scientific validity or finite-sample selective calibration.","Familywise intervals bound replay-estimation uncertainty only. Extension excluded from primary interval."]}
    data=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode();dest=root/"selective_replay_transfer.receipt.json"
    if dest.exists():need(dest.read_bytes()==data,"existing receipt differs")
    else:
        with dest.open("xb") as f:f.write(data)
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2));print("REPLAY_TRANSFER_SHA256="+sha(dest))
if __name__=="__main__":main(Path(sys.argv[1]))
