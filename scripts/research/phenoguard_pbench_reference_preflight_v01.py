"""Metadata-only feasibility check for an external benchmark-reference audit.
Does not materialise answer columns, question text, or scientific table contents.
No download, release, method selection, or protected payload access.
"""
from pathlib import Path, PurePosixPath
from collections import Counter
import hashlib,json,os,shutil,sys
import pyarrow.parquet as pq
ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"data/_staging/manifest.parquet"
EXPECTED="48b4e7e43d2517def416d2136240e932dceee2b6f2a323e4fcad862a8c90ce90"
OUT=ROOT/"data/_staging/phenoguard_pbench_reference_preflight_v0.1"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def safe_rel(s):
    need(isinstance(s,str) and s and "\\" not in s,"invalid relative file path")
    p=PurePosixPath(s)
    need(not p.is_absolute() and ".." not in p.parts,"unsafe manifest path")
    return Path(*p.parts)
def main():
    os.umask(0o077)
    need(not OUT.exists(),"preserve previous receipt")
    need(sha(MANIFEST)==EXPECTED,"manifest hash mismatch")
    f=pq.ParquetFile(MANIFEST)
    need(f.metadata.num_rows==425,"unexpected task inventory")
    columns=f.schema_arrow.names
    required=("task_id","category","dataset_path","question_path","answer_key_path")
    need(set(required)<=set(columns),"required path fields absent")
    # These are identifiers and file paths, never answer values.
    rows=f.read(columns=list(required),use_threads=False).to_pylist()
    need(len(rows)==425 and len({r["task_id"] for r in rows})==425,"task inventory")
    for r in rows:
        for k in required[2:]:safe_rel(r[k])
    hf_home=Path(os.environ.get("HF_HOME",str(Path.home()/".cache/huggingface")))
    hubs={Path(os.environ.get("HF_HUB_CACHE",str(hf_home/"hub"))),Path.home()/".cache/huggingface/hub"}
    matches=[]
    for hub in sorted(hubs):
        base=hub/"datasets--May2222--P-Bench"/"snapshots"
        if not base.is_dir():continue
        for snap in sorted(base.iterdir()):
            p=snap/"data/manifest.parquet"
            if p.is_file() and sha(p)==EXPECTED:
                matches.append(snap)
    roots=matches+[ROOT/"data/_staging/pbench",ROOT/"data/_staging/P-Bench"]
    inventories=[]
    for root in roots:
        if not root.is_dir():continue
        counts={k:sum((root/safe_rel(r[k])).is_file() for r in rows) for k in required[2:]}
        inventories.append({"root":str(root),"file_presence_counts":counts,
                            "manifest_matches":(root/"data/manifest.parquet").is_file() and sha(root/"data/manifest.parquet")==EXPECTED})
    receipt={"scope":"EXTERNAL_BENCHMARK_METADATA_ONLY","manifest_sha256":EXPECTED,
             "script_sha256":sha(Path(__file__)),"tasks":425,
             "schema":[{"field":x.name,"type":str(x.type)} for x in f.schema_arrow],
             "category_counts":dict(sorted(Counter(r["category"] for r in rows).items())),
             "matching_cached_revisions":sorted({x.name for x in matches}),
             "local_file_inventory":inventories,
             "rscript_on_path":shutil.which("Rscript"),
             "canonical_method_certified_tasks":0,
             "reference_code_certified_tasks":0,
             "source_terms_certified_tasks":0,
             "public_upstream_generator_verified":False,
             "gold_columns_materialised":False,"answer_files_read":0,
             "dataset_contents_read":0,"protected_payload_reads":0,
             "release_authorised":False,
             "limitations":["File presence is not rights, checksum or canonical-method validation.",
               "Schema fields alone do not establish a recoverable canonical analysis.",
               "Matching cache revision identifies local snapshot, not independent upstream authenticity.",
               "No Rscript on PATH does not rule out a cluster module.",
               "No outcome-dependent catalogue selection permitted."]}
    OUT.mkdir(mode=0o700)
    p=OUT/"receipt.json"
    with p.open("x") as h:json.dump(receipt,h,indent=2,allow_nan=False);h.write("\n")
    print(json.dumps(receipt,indent=2));print("PBENCH_REFERENCE_PREFLIGHT_SHA256="+sha(p))
if __name__=="__main__":main()
