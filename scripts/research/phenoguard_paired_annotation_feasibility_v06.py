"""Source-first annotation feasibility, AI-assisted research.
Only explicit open data licences accepted automatically. No image/archive/model
downloads. CSV acquisition is full-file exposure; reserved plant outcomes are
not summarised, but this is NOT an independently blinded held-out cohort.
"""
import csv,hashlib,json,os,re,sys
from pathlib import Path
from decimal import Decimal, InvalidOperation
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[2]
ST=ROOT/"data/_staging"
PRE=ST/"phenoguard_paired_source_inventory_v0.1/receipt.json"
PIN="c88a184a502b5589ceefc106952b9e508b8c5faa91afb966e1d11dfe2d6373e4"
CACHE=ST/"phenoguard_paired_annotation_feasibility_v0.3"
OUT=ST/"phenoguard_paired_annotation_feasibility_v0.6"
V05=ST/"phenoguard_paired_annotation_feasibility_v0.5/receipt.json"
V05_PIN="74166af29653867ee499b74fedce1e8dd65acdbd13e57db859197f8ab429e9af"
V04=ST/"phenoguard_paired_annotation_feasibility_v0.4/receipt.json"
V04_PIN="3c89610688691e2d7dcf03e18852dcd5f26061c90f4e386c3dba45bddc8e1d41"
CACHE_PIN="b5e209f8216f3062cbb027761550f45a538fb4e5b39f1324c3fa6fa8c53bda8a"
EXPECTED_ROWS={"maize_count":122290,"maize_tip":12229,"sorghum_count":27770,"sorghum_tip":5554}
FILES={
 "maize_count":(13056512,24984008,"corn_leaf_number.csv",9961815,"60b70e0e042e5d9006613eea6eddbb15"),
 "maize_tip":(13056524,24984632,"corn_leaf_tip_pixel.csv",3759535,"3ea08ff9f61d7bfdc216b857d069eaec"),
 "sorghum_count":(13056548,24984650,"sorghum_leaf_number.csv",1940584,"d198418d1e3e878c314e31dc899ca511"),
 "sorghum_tip":(13056527,24984875,"sorghum_leaf_tip_pixel.csv",1706823,"99440f29e1d2942fd564099078b8d1d8")}
CFG={"scope":"SOURCE_FEASIBILITY_ONLY","split":"SHA256 of fixed salt + crop + greenhouse plant ID, first 64 bits mod 5 == 0; same ID across experiments stays together","seed_salt":"phenoguard-paired-dev-20261203-v1","unit":"crop, experiment, plant ID, imaging date; one row per angle required","no_independent_test_release":True}
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    with p.open("x") as f:json.dump(v,f,indent=2,allow_nan=False);f.write("\n")
def dev(crop,plant):
    return int(hashlib.sha256((CFG["seed_salt"]+":"+crop+":"+plant).encode()).hexdigest()[:16],16)%5==0
def open_rights(value):
    # Require explicit identifier or licence URI, not generic open access.
    v=str(value).strip().lower().rstrip("/")
    return v in {"cc-by-4.0","cc0-1.0","https://creativecommons.org/licenses/by/4.0","http://creativecommons.org/licenses/by/4.0","https://creativecommons.org/publicdomain/zero/1.0","http://creativecommons.org/publicdomain/zero/1.0"}
PAT=re.compile(r"(?P<plant>.+?)_(?P<day>\d{4}-\d{2}-\d{2})_(?P<time>\d{2}-\d{2}-\d{2}(?:\.\d+)?)_Vis_SV_(?P<angle>\d+)(?:\.Crp)?\.jpg$",re.I)
def parse_name(n):
    m=PAT.fullmatch(n.strip().replace(chr(92),"/").rsplit("/",1)[-1])
    need(m is not None,"unrecognised image name")
    return m.groupdict()
def integer(s):
    try:x=Decimal(s.strip())
    except InvalidOperation:raise ValueError("invalid annotation number")
    need(x.is_finite() and x>=0 and x==x.to_integral_value(),"nonfinite, negative or nonintegral annotation")
    return int(x)
HEADERS={
 "maize_count":["exp","fn","genotype","ln","viewing_angle"],
 "maize_tip":["exp","fn","genotype","intact","damaged","invisible","coordinate"],
 "sorghum_count":["fn","genotype","ln","angle"],
 "sorghum_tip":["fn","genotype","intact","damaged","invisible","coordinate"]}
def canonical(obj):
    return json.loads(json.dumps(obj,allow_nan=False))
def selftest():
    need(canonical({10:11751})=={"10":11751},"JSON key regression")
    for s,n in (("8",8),("8.0",8),(" 9.000 ",9),("0.0",0)):
        need(integer(s)==n,"integer parsing regression")
    for s in ("8.5","-1","NaN","Infinity","","null"):
        try:integer(s)
        except ValueError:continue
        raise AssertionError("invalid annotation accepted")
    need(parse_name("402-073-N1-WW-1_2019-05-02_09-50-30.977_Vis_SV_0.Crp.jpg")["angle"]=="0","filename regression")
    print("PAIRED_ANNOTATION_SELFTEST_PASS=true",flush=True)
def audit(path,key):
    crop,typ=key.split("_");maize=crop=="maize"
    seen=set();plants=set();groups=defaultdict(set);dv=defaultdict(list)
    duplicates=0;rowcount=0;headers=[]
    with path.open(encoding="utf-8-sig",newline="") as f:
        for j,row in enumerate(csv.reader(f,delimiter="\t")):
            if not row or all(not x.strip() for x in row):continue
            n=(5 if maize else 4) if typ=="count" else (7 if maize else 6)
            need(len(row)==n,"column count line "+str(j+1))
            off=int(maize);name=row[off].strip()
            if j==0:
                need(row==HEADERS[key],"unexpected header for "+key)
                headers=row
                print("CSV_HEADER "+key+" "+json.dumps(headers),flush=True)
                continue
            try:m=parse_name(name)
            except ValueError:raise ValueError("unrecognised image filename at row "+str(j+1)+"; header="+json.dumps(headers))
            plant=m["plant"];experiment=row[0].strip() if maize else "sorghum2017"
            k=(experiment,plant,m["day"]);a=int(m["angle"])
            ident=(experiment,plant,m["day"],m["time"],a)
            rowcount+=1;plants.add(plant)
            if ident in seen:duplicates+=1
            seen.add(ident)
            groups[k].add(a)
            if not dev(crop,plant):continue
            if typ=="count":
                value=integer(row[off+2]);v={"angle":a,"time":m["time"],"count":value,"view":row[off+3].strip()}
            else:
                intact,damaged,hidden=[integer(x) for x in row[off+2:off+5]]
                v={"angle":a,"time":m["time"],"visible_tip_count":intact+damaged,"hidden_tip_count":hidden,"annotated_tip_total":intact+damaged+hidden}
            dv[k].append(v)
    need(rowcount==EXPECTED_ROWS[key],"published row count mismatch: "+str(rowcount)+" expected "+str(EXPECTED_ROWS[key]))
    hist=Counter(len(v) for v in groups.values())
    info={"rows":rowcount,"header":headers,"plant_ids":len(plants),"development_plant_ids":sum(dev(crop,p) for p in plants),"plant_days":len(groups),"distinct_angle_count_histogram":dict(sorted(hist.items())),"duplicate_exact_image_keys":duplicates,"development_plant_days":len(dv)}
    consistent=0;multiview=0;repeat_angle=0;views=Counter();hidden=0;total=0
    for k,rs in dv.items():
        if len({r["angle"] for r in rs})!=len(rs):repeat_angle+=1;continue
        if len(rs)>1:
            multiview+=1
            field="count" if typ=="count" else "annotated_tip_total"
            consistent+=int(len({r[field] for r in rs})==1)
        if typ=="count":views.update(r["view"] for r in rs)
        else:
            hidden+=sum(r["hidden_tip_count"]>0 for r in rs);total+=len(rs)
    info.update(development_unique_angle_multiview_days=multiview,development_consistent_reference_multiview_days=consistent,
                development_duplicate_angle_days=repeat_angle,development_view_categories=dict(views),
                development_tip_rows_with_hidden=hidden if typ=="tip" else None,development_tip_rows=total if typ=="tip" else None)
    return info,dv
def main():
    os.umask(0o077)
    selftest()
    if sys.argv[1:]==["--self-test"]:return
    need(not sys.argv[1:],"unexpected arguments")
    need(not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY","WANDB_API_KEY")),"credential guard")
    need(sha(PRE)==PIN and sha(V04)==V04_PIN and sha(V05)==V05_PIN and not OUT.exists(),"prior receipt or output drift")
    v05=json.loads(V05.read_text())
    v04=json.loads(V04.read_text())
    need(v04["sources"]["maize_count"]["state"]=="DEVELOPMENT_ANNOTATION_AUDITED","maize reference receipt")
    previous=json.loads(PRE.read_text());need(previous["scope"]=="PUBLIC_METADATA_ONLY" and not previous["confirmatory_release"],"scope")
    need(sha(CACHE/"receipt.json")==CACHE_PIN,"cached receipt drift")
    cached=json.loads((CACHE/"receipt.json").read_text())
    need(cached["prior_receipt_sha256"]==PIN and not cached["confirmatory_release"],"cache scope drift")
    OUT.mkdir(mode=0o700);result={};data={}
    for key,(aid,fid,name,size,md5) in FILES.items():
        try:
            source=previous["sources"][key];need(source["state"]=="METADATA_RETRIEVED" and any(f["id"]==fid and f["name"]==name and f["size"]==size and f["computed_md5"]==md5 for f in source["files"]),"file pin")
            rp=CACHE/(key+"_rights.json")
            need(sha(rp)==cached["files"][rp.name],"cached rights drift")
            evidence=json.loads(rp.read_text())
            need(evidence["doi"]=="10.6084/m9.figshare."+str(aid)+".v1","rights DOI")
            entries=evidence["rightsList"]
            ok=bool(entries) and all(any(open_rights(e.get(k,"")) for k in ("rightsUri","rightsIdentifier")) for e in entries)
            if not ok:
                result[key]={"state":"LICENCE_UNRESOLVED","rights":evidence};continue
            p=CACHE/name
            b=p.read_bytes()
            need(sha(p)==cached["files"][name] and len(b)==size and hashlib.md5(b).hexdigest()==md5,"cached annotation bytes drift")
            print("CACHED_SOURCE_VERIFIED "+key,flush=True)
            info,dv=audit(p,key)
            previous_stats=(v04 if key=="maize_count" else v05)["sources"][key]["statistics"]
            actual=canonical(info)
            diff={k:{"actual":actual.get(k),"prior":previous_stats.get(k)} for k in set(actual)|set(previous_stats) if actual.get(k)!=previous_stats.get(k)}
            need(not diff,"substantive replay drift: "+json.dumps(diff,sort_keys=True))
            print("CANONICAL_REPLAY_PASS "+key,flush=True)
            data[key]=dv
            result[key]={"state":"DEVELOPMENT_ANNOTATION_AUDITED","rights":evidence,"csv_sha256":sha(p),"statistics":info}
        except Exception as e:
            result[key]={"state":"BLOCKED","error":type(e).__name__+": "+str(e)[:300]}
    links={}
    for crop in ("maize","sorghum"):
        ck,tk=crop+"_count",crop+"_tip"
        if ck not in data or tk not in data:continue
        c,t=data[ck],data[tk]
        n=equal=0;gap=0;inconsistent=0;tip_only=0;matched_days=set();matched_plants=set();gap_hist=Counter();matches_by_view=Counter();gap_by_view=Counter()
        for k in sorted(set(c)&set(t)):
            cm={(r["time"],r["angle"]):r for r in c[k]}
            tm={(r["time"],r["angle"]):r for r in t[k]}
            if len(cm)!=len(c[k]) or len(tm)!=len(t[k]):continue
            for a in set(cm)&set(tm):
                n+=1;equal+=int(cm[a]["count"]==tm[a]["annotated_tip_total"])
                gap+=int(tm[a]["hidden_tip_count"]>0)
                matched_days.add(k);matched_plants.add(k[1])
                gap_hist[tm[a]["hidden_tip_count"]]+=1
                matches_by_view[cm[a]["view"]]+=1
                gap_by_view[cm[a]["view"]]+=int(tm[a]["hidden_tip_count"]>0)
                inconsistent+=int(cm[a]["count"]!=tm[a]["annotated_tip_total"])
        links[crop]={"development_shared_plant_days":len(set(c)&set(t)),"exact_time_angle_matches":n,"matched_plant_days":len(matched_days),"matched_plant_ids":len(matched_plants),"count_equals_tip_total":equal,"count_differs_from_tip_total":inconsistent,"matched_tip_rows_with_hidden":gap,"hidden_tip_count_histogram":dict(sorted(gap_hist.items())),"matched_rows_by_published_view_category":dict(matches_by_view),"hidden_rows_by_published_view_category":dict(gap_by_view)}
    need(all(v["state"]=="DEVELOPMENT_ANNOTATION_AUDITED" for v in result.values()),"one or more source audits incomplete: "+json.dumps(result))
    need(canonical(links["sorghum"])==v05["development_cross_release_linkage"]["sorghum"],"sorghum linkage replay drift")
    # The previously frozen day-level cohort is retained. Separately report
    # exact timestamp-angle matches on repeated-angle days; these are not
    # asserted to be simultaneous or independent acquisition sessions.
    extra={}
    for crop in ("maize","sorghum"):
        c,t=data[crop+"_count"],data[crop+"_tip"]
        unique=multi=zero=exact=equal=unmatched=0
        hidden=Counter()
        eligible_days=0
        for k,rs in t.items():
            cs=c.get(k,[])
            if len({r["angle"] for r in rs})>1:multi+=1
            else:unique+=1
            lookup={(r["time"],r["angle"]):r for r in cs}
            need(len(lookup)==len(cs),"duplicate count timestamp-angle keys")
            eligible_days+=int(len({r["angle"] for r in cs})==len(cs))
            for row in rs:
                key=(row["time"],row["angle"])
                if key not in lookup:unmatched+=1;continue
                exact+=1
                equal+=int(row["annotated_tip_total"]==lookup[key]["count"])
                hidden[row["hidden_tip_count"]]+=1
        extra[crop]={"development_tip_days_one_distinct_angle":unique,
          "development_tip_days_multiple_distinct_angles":multi,
          "development_days_with_no_repeated_count_angles":eligible_days,
          "exact_matched_tip_rows_all_days":exact,"unmatched_tip_rows_all_days":unmatched,
          "matched_count_equals_tip_total_all_days":equal,"matched_hidden_tip_histogram_all_days":dict(sorted(hidden.items())),
          "supports_direct_multiview_visibility_comparison":multi>0}
    r={"config":CFG,"v05_receipt_sha256":V05_PIN,"all_source_replays_pass":True,"visibility_annotation_support":extra,"previous_partial_audit_sha256":V04_PIN,"cached_receipt_sha256":CACHE_PIN,"new_downloads":0,"prior_receipt_sha256":PIN,"script_sha256":sha(Path(__file__)),"sources":result,"development_cross_release_linkage":links,
       "files":{p.name:sha(p) for p in sorted(OUT.iterdir()) if p.is_file()},
       "image_payload_reads":0,"model_downloads":0,"gpu_calls":0,"confirmatory_release":False,"novelty_established":False,
       "warning":"Whole annotation CSVs downloaded only when explicit licence gate passes. Reserved outcomes not summarised, but no independent custodian or blinded test established. Consistent propagated labels are not independent truth."}
    write(OUT/"receipt.json",r);print(json.dumps(r,indent=2,allow_nan=False));print("PAIRED_ANNOTATION_RECEIPT_SHA256="+sha(OUT/"receipt.json"))
if __name__=="__main__":main()
