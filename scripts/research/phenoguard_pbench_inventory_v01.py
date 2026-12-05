"""Public competitor inventory audit, metadata/question columns only.

Requires user-authorised access to the original P-Bench manifest.parquet.
No download, tokens, models, outcome tables, answer keys, or protected PhenoLeaf
data. The manifest itself contains reference answers; selecting columns avoids
loading those into this analysis, not claiming the local file is blinded.
Regex flags are triage, not scientific labels or proof of novelty.
"""
import argparse
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import os
import re

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/_staging/phenoguard_pbench_inventory_v0.1"
COLS=("task_id","category","source_prefix","source_id","variant","base_task_name","is_synthetic","difficulty","question")
PATTERNS={
    "assignment":r"\b(?:randomi[sz]\w*|randomly assign\w*|allocation|assignment mechanism)\b",
    "block_cluster":r"\b(?:block(?:s|ed|ing)?|cluster(?:s|ed|ing)?|stratif\w*|split[- ]plot)\b",
    "paired_repeat":r"\b(?:paired|matched|repeated measures|within.subject|subsampl\w*)\b",
    "missing_design":r"\b(?:unknown|undocumented|not (?:specified|reported|recorded|available)|unclear|missing information|underspecified)\b",
    "ambiguity":r"\b(?:ambigu\w*|plausible|compatible|alternative (?:design|assumption|interpretation)s?|sensitivity analysis)\b",
    "clarification":r"\b(?:clarif\w*|ask (?:the|a) (?:user|researcher|investigator)|insufficient information|cannot determine|not identifiable|under.?determined|abstain)\b",
    "randomisation_inference":r"\b(?:randomi[sz]ation inference|randomi[sz]ation test|permutation test|exact test|Fisher.s exact)\b",
}
def require(ok,reason):
    if not ok:raise ValueError(reason)

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser()
    ap.add_argument("manifest",type=Path)
    ap.add_argument("--authorised-access",action="store_true",
        help="Confirm legitimate access and local research-use permission; no redistribution")
    args=ap.parse_args()
    require(args.authorised_access,"explicit authorised access required")
    require(not OUT.exists(),"preserve previous audit")
    p=args.manifest.resolve()
    require(p.name=="manifest.parquet" and p.is_file() and 0<p.stat().st_size<=20_000_000,"expected bounded original manifest.parquet")
    import pyarrow
    import pyarrow.parquet as pq
    f=pq.ParquetFile(p)
    require(f.metadata.num_rows==425,"unexpected task inventory; review release/version")
    require(set(COLS)<=set(f.schema_arrow.names),"manifest schema mismatch")
    # Only these fields materialised. Do not load p_value/decision or read CSV files.
    rows=f.read(columns=list(COLS),use_threads=False).to_pylist()
    require(len(rows)==425 and len({r["task_id"] for r in rows})==425,"duplicate/missing task ID")
    require(all(all(isinstance(r[c],str) and r[c].strip() for c in ("task_id","category","source_prefix","source_id","base_task_name","difficulty","question")) and type(r["is_synthetic"]) is bool for r in rows),"invalid manifest fields")
    require(set(r["difficulty"] for r in rows)=={"Easy","Hard"},"unexpected difficulty")
    flags={k:re.compile(v,re.I) for k,v in PATTERNS.items()}
    triage=[]
    for r in sorted(rows,key=lambda v:v["task_id"]):
        tags={k:bool(v.search(r["question"])) for k,v in flags.items()}
        triage.append({**{k:r[k] for k in COLS if k!="question"},
            "question_sha256":hashlib.sha256(r["question"].encode()).hexdigest(),
            **tags,"priority_manual_review":tags["assignment"] and (tags["missing_design"] or tags["ambiguity"] or tags["clarification"])})
    def counts(key):return dict(sorted(Counter(r[key] for r in rows).items()))
    # Export all task identifiers for manual assessment. No question text or answers.
    # A false flag is not a negative label. Every question must be assessed for any exhaustive claim.
    receipt={"scope":"COMPETITOR_METADATA_TRIAGE_ONLY","source":"https://huggingface.co/datasets/May2222/P-Bench",
        "input_sha256":sha(p),"input_bytes":p.stat().st_size,"script_sha256":sha(Path(__file__)),
        "pyarrow_version":pyarrow.__version__,"tasks":len(rows),
        "source_prefix_counts":counts("source_prefix"),"category_counts":counts("category"),
        "difficulty_counts":counts("difficulty"),"distinct_source_ids":len({(r["source_prefix"],r["source_id"]) for r in rows}),
        "distinct_base_task_ids":len({(r["source_prefix"],r["source_id"],r["base_task_name"]) for r in rows}),
        "synthetic_count":sum(r["is_synthetic"] for r in rows),
        "patterns":PATTERNS,"flag_counts":{k:sum(r[k] for r in triage) for k in (*PATTERNS,"priority_manual_review")},
        "manual_reviewed_tasks":0,"full_semantic_inventory_audit_complete":False,
        "novelty_established":False,"release_authorised":False,
        "reference_answer_columns_loaded":False,"underlying_table_reads":0,"protected_payload_reads":0,
        "new_model_calls":0,
        "limitations":["Local hash does not establish upstream revision authenticity; retain authorised download revision separately.",
        "Source/base ID counts are not independent study counts.",
        "Lexical flags have unknown precision and recall. Review all 425 questions, not just flagged items, before asserting absence of a capability.",
        "Manifest includes gold columns not materialised here; no claim of blinded competitor dataset.",
        "No third-party dataset redistribution or licensing clearance implied."]}
    OUT.mkdir(mode=0o700)
    table=OUT/"manual_review.tsv"
    fieldnames=list(triage[0])+["reviewer","assignment_law_supplied","compatible_design_set_supplied","decision_identifiability_explicitly_asked","clarification_credited","evidence_location","review_state"]
    with table.open("x",newline="",encoding="utf-8") as h:
        w=csv.DictWriter(h,fieldnames=fieldnames,delimiter="\t")
        w.writeheader()
        for r in triage:w.writerow({**r,"review_state":"NOT_REVIEWED"})
    receipt["manual_review_template_sha256"]=sha(table)
    dest=OUT/"receipt.json"
    with dest.open("x") as h:json.dump(receipt,h,indent=2,allow_nan=False);h.write("\n")
    print(json.dumps(receipt,indent=2))
    print("PBENCH_INVENTORY_SHA256="+sha(dest))
if __name__=="__main__":main()
