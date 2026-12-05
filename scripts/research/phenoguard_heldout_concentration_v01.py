"""Post-result concentration diagnostics, static source inventory; no external code execution."""
import ast,csv,hashlib,json,sys,urllib.request,statistics
from pathlib import Path
from collections import Counter
from itertools import combinations
from concurrent.futures import ThreadPoolExecutor
REV="c96aaefc2efb3a55d8d74d6157e96129b4a57309"
RECEIPT="b41b520256e9965c82eae3ad2e3937a1f1adec97bb534c17cbef0f6718c0f72e"
MANIFEST="c75ae4c5c48f664b83462e714e302c748641cb14"
PROTOCOL="528cc49f4434f87bcf9bdab8183c4689360a00c5"
REPO="Davidvandijcke/inference_after_coding_agents_replication"
def need(c,m):
    if not c:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def preserve(p,b):
    if p.exists():need(p.read_bytes()==b,"existing file differs: "+str(p))
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(b)
def describe(a):
    return {"min":min(a),"median":statistics.median(a),"max":max(a)} if a else None
def analyze(rows):
    counts=Counter({k:0 for k in ("size_ineligible","numeric_tie","power_overlap","concordant","reversed")})
    edges=[]
    for x,y in combinations(rows,2):
        if not(x["size_certified"] and y["size_certified"]):counts["size_ineligible"]+=1;continue
        if abs(x["numeric_agreement"]-y["numeric_agreement"])<=1e-9:counts["numeric_tie"]+=1;continue
        hi,lo=(x,y) if x["numeric_agreement"]>y["numeric_agreement"] else (y,x)
        if lo["effect_interval"][1]<hi["effect_interval"][0]:counts["concordant"]+=1;continue
        if hi["effect_interval"][1]>=lo["effect_interval"][0]:counts["power_overlap"]+=1;continue
        counts["reversed"]+=1
        edges.append({"higher_score":hi["slot"],"higher_power":lo["slot"],
          "score_loss":hi["numeric_agreement"]-lo["numeric_agreement"],
          "power_gain_pp":(lo["effect_count"]-hi["effect_count"])/20,
          "null_delta_pp":(lo["null_count"]-hi["null_count"])/20,
          "same_threshold":lo["threshold"]==hi["threshold"],
          "nominal_power_gain_pp":(lo["nominal_effect_count"]-hi["nominal_effect_count"])/20,
          "nominal_null_delta_pp":(lo["nominal_null_count"]-hi["nominal_null_count"])/20,
          "certified_no_worse_size":lo["null_interval"][1]<=hi["null_interval"][0]})
    need(sum(counts.values())==len(rows)*(len(rows)-1)//2,"pair accounting")
    h=Counter(e["higher_score"] for e in edges);l=Counter(e["higher_power"] for e in edges);degrees=h+l
    left=[len(edges)-degrees[x["slot"]] for x in rows]
    active=edges[:];greedy=[]
    for _ in range(5):
        d=Counter(s for e in active for s in (e["higher_score"],e["higher_power"]))
        if not d:break
        s=min(d,key=lambda s:(-d[s],s))
        active=[e for e in active if s not in (e["higher_score"],e["higher_power"])]
        greedy.append({"removed_slot":s,"remaining_reversals":len(active)})
    result={"pairs":dict(counts),"higher_score_endpoints":dict(sorted(h.items())),"higher_power_endpoints":dict(sorted(l.items())),"unique_endpoints":len(degrees),
      "largest_endpoint_degree":max(degrees.values(),default=0),"leave_one_out_remaining":describe(left),"greedy_removal":greedy,
      "same_threshold":sum(e["same_threshold"] for e in edges),"empirical_no_worse_size":sum(e["null_delta_pp"]<=0 for e in edges),
      "certified_no_worse_size":sum(e["certified_no_worse_size"] for e in edges),
      "nominal_power_higher":sum(e["nominal_power_gain_pp"]>0 for e in edges),
      "nominal_power_higher_and_null_no_worse":sum(e["nominal_power_gain_pp"]>0 and e["nominal_null_delta_pp"]<=0 for e in edges),
      "power_gain_pp":describe([e["power_gain_pp"] for e in edges]),"null_delta_pp":describe([e["null_delta_pp"] for e in edges]),"score_loss":describe([e["score_loss"] for e in edges])}
    return result,edges
def main(root,manifest):
    b=(root/"receipt.json").read_bytes();need(sha(b)==RECEIPT,"prior receipt")
    prior=json.loads(b);rows=prior["rows"]
    need(len(rows)==200 and {r["slot"] for r in rows}==set(range(200)),"slots")
    eligible=[r for r in rows if r["status"]=="METADATA_ALIGNED_ONLY"];need(len(eligible)==163,"eligible")
    results={};all_edges=[]
    for arm,n in (("moderate",260),("strong",57)):
        summary,edges=analyze([r for r in eligible if r["arm"]==arm]);need(summary["pairs"]["reversed"]==n and summary["pairs"]["concordant"]==0,"primary replication")
        results[arm]=summary;all_edges.extend(edges)
    print("PRIMARY_PAIR_ACCOUNTING_PASS=true",flush=True)
    print(json.dumps(results,indent=2),flush=True)
    b=manifest.read_bytes();need(blob(b)==MANIFEST,"program manifest");m=json.loads(b);need(m["revision"]==REV and len(m["files"])==200,"manifest")
    paths={x["session_id"]:x for x in m["files"]};need(len(paths)==200,"manifest uniqueness")
    b=(root/"originals.csv").read_bytes();need(blob(b)=="584052cfd6aa44252ad08ea78fe1ed62bd7dad32","original metadata")
    meta={int(r["slot"]):r for r in csv.DictReader(b.decode("utf-8").splitlines())}
    need(set(meta)==set(range(200)) and {r["session_id"] for r in meta.values()}==set(paths),"source join")
    def fetch(r):
        slot=r["slot"];p=paths[meta[slot]["session_id"]];target=root/"static_programs"/f"{slot:03d}.py.txt"
        if target.exists():raw=target.read_bytes()
        else:
            url=f"https://raw.githubusercontent.com/{REPO}/{REV}/{p['path']}"
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PhenoGuard-static-audit"}),timeout=60) as f:raw=f.read(p["bytes"]+1)
        need(len(raw)==p["bytes"] and blob(raw)==p["blob"],"program source "+str(slot))
        preserve(target,raw)
        try:
            tree=ast.parse(raw.decode("utf-8-sig"))
            digest=sha(ast.dump(tree,include_attributes=False).encode())
            status="PARSED"
        except (UnicodeError,SyntaxError,ValueError,RecursionError):
            digest=None;status="UNRESOLVED"
        return {"slot":slot,"arm":r["arm"],"source_path":p["path"],"git_blob":p["blob"],"sha256":sha(raw),"ast_sha256":digest,"parse_status":status,"scientific_validity":"UNKNOWN"}
    with ThreadPoolExecutor(max_workers=4) as pool:
        programs=list(pool.map(fetch,sorted(eligible,key=lambda r:r["slot"])))
    need(len(programs)==163,"source coverage")
    groups=Counter(r["ast_sha256"] for r in programs if r["ast_sha256"] is not None)
    byslot={p["slot"]:p for p in programs}
    winners={e["higher_power"] for e in all_edges};losers={e["higher_score"] for e in all_edges}
    static={"programs":len(programs),"unique_text_hashes":len({p["sha256"] for p in programs}),"unique_ast_hashes":len(groups),"parse_unresolved":sum(p["ast_sha256"] is None for p in programs),"higher_power_endpoints":len(winners),"higher_power_distinct_ast":len({byslot[s]["ast_sha256"] for s in winners if byslot[s]["ast_sha256"] is not None}),"higher_score_endpoints":len(losers),"higher_score_distinct_ast":len({byslot[s]["ast_sha256"] for s in losers if byslot[s]["ast_sha256"] is not None})}
    out={"scope":"POST_RESULT_CONCENTRATION_AND_STATIC_INVENTORY_NOT_SCIENTIFIC_ADJUDICATION","protocol":PROTOCOL,"prior_receipt":RECEIPT,"runner_sha256":sha(Path(__file__).read_bytes()),"program_manifest_blob":MANIFEST,"summaries":results,"static":static,"edges":all_edges,"programs":programs,"new_model_calls":0,"external_programs_executed":0}
    p=root/"concentration.receipt.json";preserve(p,(json.dumps(out,indent=2,allow_nan=False)+"\n").encode())
    print("STATIC_SOURCE_INVENTORY",json.dumps(static,indent=2),flush=True)
    print("CONCENTRATION_SHA256="+sha(p.read_bytes()),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
