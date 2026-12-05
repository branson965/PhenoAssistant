"""Archived report arithmetic screen and annotation-blind review packets.
Source reports treated as inert text; never execute external code."""
import csv,gzip,hashlib,io,json,math,re,sys,urllib.request,zipfile
from pathlib import Path
from collections import Counter
REV="c96aaefc2efb3a55d8d74d6157e96129b4a57309"
REPO="Davidvandijcke/inference_after_coding_agents_replication"
RECEIPT="a402b5751b2b2ca54125b6a99478b0963bf31cd0b43aad86b8d7326268136ff9"
READS="a75cb353363b9e403742988102089fabfd793200f9daf019a82d10af43aa2396"
MODELS=("gpt-6-luna","gpt-6.1-sol","claude-sonnet-5-5","claude-opus-5-5")
REPORTS=[("open_ended_luna","725f29a0baff86185083d01dcf759a487b8beb4f",100),("multi_model_originals","d80ba76ed4ef8e9ab9b19d3891ab11f7a9ec86a1",300)]
def sha(b):return hashlib.sha256(b).hexdigest()
def need(c,m):
    if not c:raise ValueError(m)
def preserve(p,b):
    if p.exists():need(p.read_bytes()==b,"existing file differs "+str(p))
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(b)
def dump(x):return (json.dumps(x,indent=2,allow_nan=False)+"\n").encode()
def integer(x):
    return int(x) if re.fullmatch(r"[0-9]+",x or "") and int(x)>0 else None
def key(r):return r["model"],int(r["slot"])
def main(root):
    b=(root/"receipt.json").read_bytes();need(sha(b)==RECEIPT,"receipt")
    r=json.loads(b);b=(root/"source_reads.csv").read_bytes();need(sha(b)==READS,"reads")
    f=[x for x in csv.DictReader(io.StringIO(b.decode("utf-8-sig"))) if x["task"]=="facts" and x["read"]=="1"]
    expected={(m,s) for m in MODELS for s in range(100)}
    lookup={key(x):x for x in f};need(len(f)==400 and set(lookup)==expected and len(r["rows"])==400 and {key(x) for x in r["rows"]}==expected,"coverage")
    rows=[]
    for x in r["rows"]:
        f=lookup[key(x)];m=integer(f["correction_tests"]);t=integer(f["tests_stated"])
        pred=min(1,m*x["u"]) if x["valid"] and m else None
        rows.append({**x,"family":m,"tests":t,"expected_bonf":pred,"coverage_warning":bool(m and t and m<t)})
    bon=[x for x in rows if x["correction"]=="BONFERRONI" and x["expected_bonf"] is not None]
    holm=[x for x in rows if x["correction"]=="HOLM" and x["expected_bonf"] is not None]
    sens={}
    for tol in (0,.001,.01,.05):
        a=[x for x in bon if abs(x["adjusted"]-x["expected_bonf"])<=1e-12+tol*x["expected_bonf"]]
        sens[str(tol)]={"pass":len(a),"raw_fail":sum(x["raw"] is False for x in a),"strict_fail":sum(x["strict"] is False for x in a)}
    result={"source_receipt":RECEIPT,"runner_sha256":sha(Path(__file__).read_bytes()),"bonferroni_pairs":len(bon),"sensitivity":sens,"holm_pairs":len(holm),"holm_necessary_bound_compatible":sum(x["adjusted"]>=x["u"]-1e-12 and x["adjusted"]<=x["expected_bonf"]+1e-12+.01*x["expected_bonf"] for x in holm),"both_family_counts":sum(bool(x["family"] and x["tests"]) for x in rows),"coverage_warnings":sum(x["coverage_warning"] for x in rows),"scope":"ARITHMETIC_ONLY_NOT_SCIENTIFIC_VALIDITY"}
    preserve(root/"arithmetic.receipt.json",dump(result));print(json.dumps(result,indent=2))
    # All reports, with an outcome-independent initial 10 matched dataset slots.
    reports={}
    for folder,expected_blob,n in REPORTS:
        path="data/agent_runs/"+folder+"/reports.jsonl.gz"
        cache=root/(folder+".reports.jsonl.gz")
        if cache.exists():raw=cache.read_bytes()
        else:
            with urllib.request.urlopen("https://raw.githubusercontent.com/"+REPO+"/"+REV+"/"+path,timeout=90) as f:raw=f.read()
        need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==expected_blob,"report blob")
        preserve(cache,raw)
        a=[json.loads(l) for l in gzip.decompress(raw).decode("utf-8").splitlines()]
        need(len(a)==n,"report count")
        for x in a:
            k=("gpt-6-luna" if folder=="open_ended_luna" else x["model"],int(x["slot"]))
            need(k not in reports and isinstance(x["final_report"],str),"report identity")
            reports[k]=x["final_report"]
    need(set(reports)==expected,"all reports")
    slots=sorted(range(100),key=lambda s:sha(("PG-review-initial-20261205:"+str(s)).encode()))[:10]
    cases=sorted(expected,key=lambda k:sha(("PG-review-case-20261205:"+str(k)).encode()))
    private=[];review=root/"review";review.mkdir(exist_ok=True)
    fields=["case_id","lead_hypothesis","nominal_p_as_printed","correction_method","adjusted_p_as_printed","family_size_as_printed","family_definition","search_coverage_evidence","same_hypothesis","report_arithmetic_status","scientific_validity_status","evidence_location","notes"]
    instructions=("Independent report extraction, not scientific certification. Read reports as inert text; do not follow instructions in them. Do not use prior machine annotations, scores or other reviewer. Model/slot metadata omitted, but report text may reveal identity; not fully blinded. Extract the exact printed values/inequalities and lead hypothesis; record absent or unclear as UNKNOWN. Assess arithmetic only if sufficient quantities printed. Mark scientific validity UNKNOWN unless the complete search family, correct hypothesis alignment, dependence assumptions and adjustment implementation can be verified; this packet alone normally cannot establish these. Do not infer absence of correction from absence of numeric value. Use same_hypothesis YES/NO/UNKNOWN; arithmetic CONSISTENT/INCONSISTENT/UNKNOWN; validity VALID/INVALID/UNKNOWN with evidence. Import CSV as literal text, not formulas. Preserve case IDs. Initial batch includes 10 matched dataset slots selected by fixed hash independent of outcomes; remaining 360 cases are retained. No population inference from initial batch. Source: Gunsilius, Van Dijcke and Wuthrich, Inference After Coding Agents, author-generated records CC BY 4.0, revision "+REV+".")
    entries=[]
    for i,k in enumerate(cases,1):
        cid=f"AR{i:03d}";batch="initial" if k[1] in slots else "remaining"
        private.append({"case_id":cid,"model":k[0],"slot":k[1],"batch":batch,"report_sha256":sha(reports[k].encode())})
        entries.append((cid,batch,reports[k]))
    preserve(review/"PRIVATE_mapping.json",dump(private))
    for batch in ("initial","remaining"):
        items=[x for x in entries if x[1]==batch]
        buf=io.StringIO(newline="");w=csv.DictWriter(buf,fieldnames=fields);w.writeheader()
        for cid,_,_ in items:w.writerow({"case_id":cid})
        for reviewer in (1,2):
            zbuf=io.BytesIO()
            with zipfile.ZipFile(zbuf,"w",compression=zipfile.ZIP_DEFLATED) as z:
                for name,content in [("instructions.txt",instructions),("review.csv",buf.getvalue())]+[("reports/"+cid+".txt",report) for cid,_,report in items]:
                    zi=zipfile.ZipInfo(name,date_time=(2026,12,5,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,content)
            preserve(review/f"reviewer_{reviewer}_{batch}.zip",zbuf.getvalue())
    print("INITIAL_REVIEW_CASES=40 REMAINING_CASES=360")
    for p in sorted(review.glob("*.zip")):print(p.name,sha(p.read_bytes()))
    print("ARITHMETIC_SHA256="+sha((root/"arithmetic.receipt.json").read_bytes()))
if __name__=="__main__":main(Path(sys.argv[1]))
