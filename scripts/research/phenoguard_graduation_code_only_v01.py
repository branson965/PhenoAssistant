"""Download only released Stata source scripts from the locked graduation metadata.
Never execute them; never download data archives, outputs or benchmark keys.
"""
import argparse,hashlib,json,re,urllib.request
from pathlib import Path
LOCK="c066fac50246aab65534419b1a4919d5a8e63fbd5e01b9cdf640dae8479951ca"
DOI="10.7910/DVN/NHIXNT"
IDS={3072976,2678338,2678330,2678328,2678324,2678334,2678337,3072975,2678333,2678323,3072977,2678325,2678332,2678327,2678326,3211841,2678331}
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def jsonbytes(o):return (json.dumps(o,indent=2,allow_nan=False)+"\n").encode()
def preserve(p,b):
    if p.exists():require(p.read_bytes()==b,"existing bytes differ: "+str(p))
    else:
        with p.open("xb") as f:f.write(b)
def inventory(raw):
    require(sha(raw)==LOCK,"metadata receipt hash mismatch")
    r=json.loads(raw)
    require(r["scope"]=="PUBLIC_METADATA_ONLY" and all(r[k]==0 for k in ("payload_downloads","keys_read","tables_read")),"scope mismatch")
    sources=[s for s in r["sources"] if s["doi"]==DOI]
    require(len(sources)==1,"source count")
    s=sources[0]
    require(s["version"]==[3,1] and s["version_state"]=="RELEASED" and s["license"]["rightsIdentifier"]=="CC0-1.0" and s["terms_of_use"] is None,"source metadata differs")
    files=[x for x in s["files"] if x["name"].endswith(".do")]
    require(len(files)==17 and {x["id"] for x in files}==IDS,"code inventory differs")
    for x in files:
        require(re.fullmatch(r"[0-9A-Za-z_&]+\.do",x["name"]) and x["restricted"] is False and x["type"]=="application/x-stata-syntax" and 0<x["size"]<100000 and x["checksum"]["type"]=="MD5" and re.fullmatch("[0-9a-f]{32}",x["checksum"]["value"]),"invalid file entry")
    return files
class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        require(newurl.startswith("https://"),"non-HTTPS redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def checked(b,x):
    require(len(b)==x["size"] and hashlib.md5(b).hexdigest()==x["checksum"]["value"],"source checksum mismatch")
    require(b"\x00" not in b,"unexpected binary file")
    return b
def inspect(b):
    try:t=b.decode("utf-8-sig")
    except UnicodeDecodeError:t=b.decode("latin-1")
    lines=t.splitlines()
    patterns={"asset_index":r"asset|assets","financial_inclusion":r"financ|ind_fin|savings|credit","regression":r"\b(regress|reg|areg|reghdfe|xtreg|ivreg|xi|test|lincom)\b","design":r"cluster|rand_unit|weight|strat|country|baseline|bsl|endline|followup|fup","execution_or_io":r"(^\s*(do|run|use|save|erase|shell|!|net|ssc|cd|import|export|copy)\b)|https?://"}
    return {"line_count":len(lines),"keyword_line_numbers":{k:[i for i,line in enumerate(lines,1) if re.search(p,line,re.I)] for k,p in patterns.items()}}
def main():
    p=argparse.ArgumentParser();p.add_argument("--metadata",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--approve-public-code-only",action="store_true");a=p.parse_args()
    require(a.approve_public_code_only,"explicit code-only opt-in required")
    files=inventory(a.metadata.read_bytes());a.out.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(not (a.out/"receipt.json").exists(),"preserve existing completed receipt")
    code=a.out/"source";code.mkdir(mode=0o700,exist_ok=True)
    opener=urllib.request.build_opener(HttpsOnly());records=[]
    for x in files:
        dest=code/x["name"];record={"id":x["id"],"name":x["name"],"status":"unavailable"}
        try:
            if dest.exists():b=checked(dest.read_bytes(),x)
            else:
                url="https://dataverse.harvard.edu/api/access/datafile/"+str(x["id"])
                req=urllib.request.Request(url,headers={"User-Agent":"Academic-code-only-audit/1.0"})
                with opener.open(req,timeout=30) as f:b=f.read(x["size"]+1)
                checked(b,x);preserve(dest,b)
            record.update(status="verified_inert_source",sha256=sha(b),md5=x["checksum"]["value"],bytes=len(b),**inspect(b))
        except Exception as e:record.update(error_type=type(e).__name__,error=str(e)[:200])
        records.append(record)
        print(record["id"],record["name"],record["status"],flush=True)
    valid=sum(r["status"]=="verified_inert_source" for r in records)
    receipt={"scope":"PUBLIC_GRADUATION_SOURCE_CODE_ONLY_NOT_CANONICAL_PBENCH","metadata_receipt_sha256":LOCK,"doi":DOI,"version":[3,1],"files_expected":17,"files_verified":valid,"records":records,"scripts_executed":0,"data_archives_downloaded":0,"benchmark_keys_read":0,"benchmark_tables_read":0,"canonical_reproductions":0,"rights_certified":0}
    b=jsonbytes(receipt);preserve(a.out/"receipt.json",b);print("CODE_RECEIPT_SHA256="+sha(b));print("CODE_ONLY_PASS="+str(valid==17).lower())
if __name__=="__main__":main()
