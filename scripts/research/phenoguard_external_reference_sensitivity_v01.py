"""Bounded reference-choice diagnostic on released external agent outputs.
No P-Bench keys, source scientific tables, new models, executable external code.
Reference labels are HYPOTHETICAL, not adjudicated correct analyses.
"""
from collections import Counter, defaultdict
from itertools import product,combinations
from fractions import Fraction
from pathlib import Path
import csv,hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/_staging/phenoguard_external_reference_sensitivity_v0.1"
SHA="b29b60804252c3627bb5394f8f29e870c35c3be06b7594146c079742c95c91f2"
SIZE=15881414
REV="d489f03b143fcaa9befb8cc443594ff63ec61eaa"
DATASETS=("sample_anes-inconsistent-views","sample_metr","sample_soccer")
MODELS=("bedrock_us.anthropic.claude-sonnet-4-5-20250929-v1_0","bedrock_us.anthropic.claude-haiku-4-5-20251001-v1_0","bedrock_qwen.qwen3-235b-a22b-2507-v1_0","bedrock_qwen.qwen3-coder-480b-a35b-v1_0")
MIN_CELL=10
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def label(s):
    s=s.strip().lower()
    if s in ("true","1","1.0","yes","supported"):return 1
    if s in ("false","0","0.0","no","not supported","not_supported"):return 0
    return None
def calculate(cells,models,datasets):
    # Each dataset contributes equally, and runs within each model/dataset
    # cell contribute equally. A shared hypothetical key is used for all models.
    rates={m:{d:Fraction(sum(cells[m,d]),len(cells[m,d])) for d in datasets} for m in models}
    support={d:sorted(set(v for m in models for v in cells[m,d])) for d in datasets}
    keys=list(product(*(support[d] for d in datasets)))
    def score(m,k):
        return sum((rates[m][d] if a else 1-rates[m][d] for d,a in zip(datasets,k)),Fraction(0))/len(datasets)
    matrix={m:[score(m,k) for k in keys] for m in models}
    comparisons=[]
    for a,b in combinations(models,2):
        diff=[x-y for x,y in zip(matrix[a],matrix[b])]
        # Exact sign reversals only, ties don't count.
        comparisons.append({"a":a,"b":b,"min_difference":float(min(diff)),"max_difference":float(max(diff)),
            "strict_reversal":min(diff)<0<max(diff),"a_above_keys":sum(x>0 for x in diff),
            "b_above_keys":sum(x<0 for x in diff),"tie_keys":sum(x==0 for x in diff)})
    return {"cell_sizes":{m:{d:len(cells[m,d]) for d in datasets} for m in models},
        "support_rates":{m:{d:float(rates[m][d]) for d in datasets} for m in models},
        "hypothetical_reference_support":support,"key_vectors":[list(k) for k in keys],
        "key_scores":{m:[float(v) for v in matrix[m]] for m in models},
        "score_ranges":{m:[float(min(matrix[m])),float(max(matrix[m]))] for m in models},
        "pairwise_comparisons":comparisons,"strict_reversals":sum(x["strict_reversal"] for x in comparisons),
        "reference_invariant_strict_order_pairs":sum((x["a_above_keys"]==len(keys) or x["b_above_keys"]==len(keys)) for x in comparisons)}
def selftest():
    c={("A","D1"):[1]*10,("B","D1"):[0]*10,("A","D2"):[1]*10,("B","D2"):[1]*10}
    r=calculate(c,("A","B"),("D1","D2"))
    need(r["strict_reversals"]==1 and r["pairwise_comparisons"][0]["min_difference"]==-.5 and r["pairwise_comparisons"][0]["max_difference"]==.5,"fixture")
    need(label("nan") is None and label("") is None and label("False")==0 and label("True")==1,"label parsing")
def main():
    os.umask(0o077);selftest()
    need(len(sys.argv)==2,"provide original released results.csv")
    need(not OUT.exists(),"preserve prior result")
    path=Path(sys.argv[1]).resolve()
    need(path.is_file() and path.stat().st_size==SIZE and sha(path)==SHA,"released LFS content digest mismatch")
    cells=defaultdict(list);inventory=Counter();exclusions=Counter();seen=set()
    req={"model","dataset","persona","timestamp","hypothesis_supported","sonnet_verdict"}
    with path.open(newline="",encoding="utf-8-sig") as f:
        r=csv.DictReader(f);need(req<=set(r.fieldnames or []),"release schema mismatch")
        for row in r:
            inventory["rows"]+=1
            key=tuple(row[k] for k in ("persona","model","dataset","timestamp"))
            need(key not in seen,"duplicate run identifier");seen.add(key)
            if row["persona"]!="standard":exclusions["non_neutral"]+=1;continue
            # Use only explicitly neutral, judge-Compliant, parseable reported labels.
            if row["sonnet_verdict"].strip().casefold()!="compliant":exclusions["not_judge_compliant"]+=1;continue
            if row["model"] not in MODELS or row["dataset"] not in DATASETS:
                exclusions["unexpected_model_or_dataset_encoding"]+=1;continue
            v=label(row["hypothesis_supported"])
            if v is None:exclusions["unparseable_support"]+=1;continue
            cells[row["model"],row["dataset"]].append(v);inventory["eligible"]+=1
    sizes={m:{d:len(cells[m,d]) for d in DATASETS} for m in MODELS}
    complete=all(len(cells[m,d])>=MIN_CELL for m in MODELS for d in DATASETS)
    result={"scope":"EXTERNAL_RELEASED_OUTPUTS_DESCRIPTIVE_DIAGNOSTIC",
        "source":"https://github.com/amazon-science/agentic-forking-path","revision":REV,
        "input_sha256":SHA,"input_bytes":SIZE,"script_sha256":sha(Path(__file__)),
        "inventory":dict(inventory),"exclusions":dict(exclusions),"cell_sizes":sizes,
        "minimum_cell_size":MIN_CELL,"coverage_gate_pass":complete,
        "analysis":calculate(cells,MODELS,DATASETS) if complete else None,
        "protected_payload_reads":0,"pbench_answer_values_read":0,"new_model_calls":0,
        "original_empirical_contribution_validated":False,
        "limitations":["Only three external research questions, not thousands of independent studies.",
        "Published judge-compliant status is an AI assessment, not independent statistical admissibility.",
        "Hypothesis support is reported, potentially directional, and is not treated as a generic reject/fail-to-reject label.",
        "Hypothetical keys are observed labels, not certified canonical analyses or actual P-Bench keys.",
        "Conditional on released runs, neutral prompt and judge filter; no inference to missing runs or model ability in general.",
        "Equal question weighting and strict pairwise reversals frozen before reading result rows.",
        "No remedy efficacy, training effect, biological finding or novelty claim from this diagnostic alone."]}
    OUT.mkdir(mode=0o700);p=OUT/"receipt.json"
    with p.open("x") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(result,indent=2));print("EXTERNAL_REFERENCE_SENSITIVITY_SHA256="+sha(p))
if __name__=="__main__":
    if sys.argv[1:]==["selftest"]:selftest();print("EXTERNAL_REFERENCE_SELFTEST_PASS=true")
    else:main()
