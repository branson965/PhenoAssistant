"""Public CC0 nitrogen/drought development source, one preselected outcome.

Inputs: original All_soil_plant_and_fauna_variables.xlsx downloaded from
https://doi.org/10.5061/dryad.k0p2ngfp3 (2026-04-10 public deposit).
No network, archive extraction to disk, executable workbook content, protected
payloads, new LLM or confirmation. Only selected cells parsed as observations.
Exact tests are CONDITIONAL ON STIPULATED assignment laws, not verified
historical randomisation or reproduction of the paper's mixed model.
"""
from pathlib import Path
from collections import Counter
from decimal import Decimal
from fractions import Fraction
import hashlib,json,os,re,sys,zipfile,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_design_reference_v01 as ref
OUT=ROOT/"data/_staging/phenoguard_nitrogen_source_dev_v0.1"
PRE=ROOT/"data/_staging/phenoguard_phase23_preflight_v0.1/receipt.json"
PRE_SHA="0cb19348d4029ff5b6a76eb868895a620eff2718cc6430975336e8b984a4e9f3"
REF_SHA="77e060dd6d35cfa8d0b0a94f910e35c03ffbb97a1ebe7f9d5d36586bce3f4c67"
NAME="All_soil_plant_and_fauna_variables.xlsx"
COLS=("Site","Treat","Nitrogen.add","Block","Plant.Richness")
NS={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
DR=("C","ID","RF","CD")
def need(v,m):
    if not v:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def integer(s):
    x=Decimal(s);need(x.is_finite() and x==x.to_integral_value(),"noninteger value")
    return int(x)
def workbook_rows(path):
    need(path.name==NAME and path.is_file() and path.stat().st_size<=1_000_000,"expected original small workbook")
    with zipfile.ZipFile(path) as z:
        items=z.infolist();need(len(items)<=100 and sum(i.file_size for i in items)<=10_000_000,"workbook resource cap")
        names=z.namelist();need(len(names)==len(set(names)),"duplicate zip member")
        shared=[]
        if "xl/sharedStrings.xml" in names:
            root=ET.fromstring(z.read("xl/sharedStrings.xml"))
            shared=["".join(t.text or "" for t in si.findall(".//s:t",NS)) for si in root.findall("s:si",NS)]
        def val(c):
            need(c.find("s:f",NS) is None,"formula in selected cell")
            t=c.attrib.get("t","n");v=c.find("s:v",NS)
            if t=="inlineStr":return "".join(k.text or "" for k in c.findall(".//s:t",NS))
            if v is None:return ""
            if t=="s":return shared[int(v.text)]
            need(t in ("n","str"),"unexpected selected cell type")
            return v.text or ""
        matches=[]
        for p in names:
            if not re.fullmatch(r"xl/worksheets/sheet\d+\.xml",p):continue
            rows=ET.fromstring(z.read(p)).findall("s:sheetData/s:row",NS)
            if not rows:continue
            def cells(r):
                d={}
                for c in r.findall("s:c",NS):
                    key=re.fullmatch(r"([A-Z]+)\d+",c.attrib["r"]).group(1)
                    need(key not in d,"duplicate cell column");d[key]=c
                return d
            h=cells(rows[0]);headers={}
            for k,c in h.items():
                s=val(c).strip()
                if s in COLS:
                    need(s not in headers,"duplicate required header")
                    headers[s]=k
            if set(headers)!=set(COLS):continue
            out=[]
            for row in rows[1:]:
                cs=cells(row)
                v={k:val(cs[col]).strip() if col in cs else "" for k,col in headers.items()}
                if not any(v.values()):continue
                need(all(v.values()),"incomplete selected row")
                out.append(v)
            matches.append((p,out))
        need(len(matches)==1,"exactly one matching worksheet required")
        return matches[0]
def parse_rows(rows):
    need(len(rows)==40,"expected 40 subplots")
    units={};sites=set()
    for r in rows:
        site=r["Site"];t=r["Treat"];b=integer(r["Block"]);n=integer(r["Nitrogen.add"])
        need(t in (*DR,*(d+"+N10" for d in DR)),"unexpected treatment")
        d=t.removesuffix("+N10")
        need(b in range(1,6) and n==int(t.endswith("+N10")),"design labels disagree")
        need(site==t+"."+str(b),"site/block/treatment naming drift")
        k=(b,d,n);v=integer(r["Plant.Richness"])
        need(k not in units and site not in sites and 0<=v<=10000,"duplicate or invalid unit")
        sites.add(site);units[k]=v
    expected={(b,d,n) for b in range(1,6) for d in DR for n in (0,1)}
    need(set(units)==expected,"incomplete factorial unit support")
    return units
def exact(units):
    # Condition on observed drought allocation. Treat 20 whole plots as pairs.
    # Hypothetical complete assignment is a sensitivity comparator, not actual law.
    pairs=[(units[b,d,0],units[b,d,1]) for b in range(1,6) for d in DR]
    y=tuple(v for p in pairs for v in p);z=(0,1)*20
    strata=[(tuple(range(i,i+2)),1) for i in range(0,40,2)]
    paired=ref.count_exact(y,z,strata)
    full=ref.count_exact(y,z,[(tuple(range(40)),20)])
    # Independent exact sign-flip enumeration of 2^20 assignments.
    differences=[b-a for a,b in pairs];obs=abs(sum(differences))
    sums=[0]
    for d in differences:sums=[s+d for s in sums]+[s-d for s in sums]
    tails=sum(abs(s)>=obs for s in sums)
    need(paired==(tails,1<<20),"paired exact reference disagreement")
    pv=[Fraction(*paired),Fraction(*full)]
    return {"pair_count":20,"paired_tail_counts":list(paired),"complete_tail_counts":list(full),
            "paired_p":str(pv[0]),"complete_p":str(pv[1]),"paired_p_decimal":float(pv[0]),
            "complete_p_decimal":float(pv[1]),"observed_mean_difference_nitrogen_minus_ambient":str(Fraction(sum(differences),20)),
            "conditional_decision":ref.decision(pv,True),"unverified_historical_scope_decision":ref.decision(pv,False)}
def main():
    os.umask(0o077)
    need(len(sys.argv)==2,"provide original workbook path")
    need(not OUT.exists(),"preserve existing result")
    need(sha(PRE)==PRE_SHA and sha(Path(ref.__file__))==REF_SHA,"sealed preflight/reference mismatch")
    p=Path(sys.argv[1]).resolve()
    sheet,rows=workbook_rows(p);units=parse_rows(rows);results=exact(units)
    receipt={"scope":"EXPOSED_PUBLIC_DEVELOPMENT_SOURCE_ONLY","doi":"10.5061/dryad.k0p2ngfp3",
      "published_deposit_date":"2026-04-10","input_sha256":sha(p),"input_bytes":p.stat().st_size,
      "input_name":p.name,"worksheet_member":sheet,"script_sha256":sha(Path(__file__)),
      "reference_script_sha256":REF_SHA,"prior_preflight_sha256":PRE_SHA,
      "outcome":"Plant.Richness","study_count":1,"subplots":40,"whole_plots":20,"blocks":5,
      "actual_assignment_unit_mapping_checked_against_public_schema":True,
      "historical_assignment_probabilities_verified":False,"upstream_file_digest_verified":False,
      "results":results,"new_models":0,"protected_payload_reads":0,"independent_confirmation":False,
      "novelty_established":False,"evaluation_release_authorised":False,
      "limitations":["User supplies original workbook; local hash records bytes, not upstream authenticity. Public source and documentation exposed.",
      "Only this preselected integer outcome; no outcome selection or significance-based promotion.",
      "Uniform independent paired allocation and no interference are stipulated assumptions, not established historical facts.",
      "Complete randomisation is hypothetical. This is not a replication of the authors' mixed-effects analysis.",
      "One study, not 20 independent experiments; do not infer prevalence or novel efficacy."]}
    OUT.mkdir(mode=0o700)
    f=OUT/"receipt.json"
    with f.open("x") as h:json.dump(receipt,h,indent=2,allow_nan=False);h.write("\n")
    print(json.dumps(receipt,indent=2));print("NITROGEN_SOURCE_DEV_SHA256="+sha(f))
if __name__=="__main__":main()
