"""Bounded P-Bench question-only reviewer packet. Never open tables or keys."""
import argparse,csv,hashlib,io,json,os,zipfile
from pathlib import Path,PurePosixPath
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq
from huggingface_hub import HfApi,hf_hub_download
REPO="May2222/P-Bench"
REV="402205db5904b45b3f1f0aca895980f712fd61d3"
MANIFEST="48b4e7e43d2517def416d2136240e932dceee2b6f2a323e4fcad862a8c90ce90"
PROTOCOL="9c849bb990ad96514ab283a2388fb70ea7d1e332"
def need(c,m):
    if not c:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def preserve(p,b):
    if p.exists():need(p.read_bytes()==b,"existing evidence differs: "+p.name)
    else:
        with p.open("xb") as f:f.write(b)
def safe(s):
    need(isinstance(s,str) and s and "\\" not in s,"unsafe path")
    p=PurePosixPath(s)
    need(not p.is_absolute() and ".." not in p.parts and p.name=="question.txt" and p.as_posix()==s,"not exact question path")
    return s
def jbytes(x):return (json.dumps(x,indent=2,allow_nan=False)+"\n").encode()
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--approve-question-only",action="store_true")
    a.add_argument("--manifest",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True)
    args=a.parse_args();need(args.approve_question_only,"question-only opt-in required")
    os.umask(0o077)
    need(sha(args.manifest.read_bytes())==MANIFEST,"manifest provenance")
    f=pq.ParquetFile(args.manifest)
    fields=["task_id","category","question_path"]
    need(set(fields)<=set(f.schema_arrow.names) and f.metadata.num_rows==425,"manifest schema")
    rows=f.read(columns=fields,use_threads=False).to_pylist()
    need(len(rows)==425 and len({r["task_id"] for r in rows})==425,"inventory")
    rows=sorted(rows,key=lambda r:str(r["task_id"]))
    expected={safe(r["question_path"]) for r in rows}
    need(len(expected)==425,"question path uniqueness")
    remote=HfApi().list_repo_files(REPO,repo_type="dataset",revision=REV)
    actual={safe(p) for p in remote if PurePosixPath(p).name=="question.txt"}
    need(actual==expected,"remote question inventory mismatch")
    args.out.mkdir(parents=True,exist_ok=True)
    # Each file is an explicitly allowed question.txt at the frozen revision.
    def get(r):
        path=safe(r["question_path"])
        p=Path(hf_hub_download(REPO,filename=path,repo_type="dataset",revision=REV))
        need(p.stat().st_size<=1024*1024,"question size")
        b=p.read_bytes();need(b and b.decode("utf-8-sig").strip(),"empty/non-UTF8 question")
        return b
    with ThreadPoolExecutor(max_workers=4) as ex:raw=list(ex.map(get,rows))
    ids=[f"Q{i:04d}" for i in range(1,426)]
    mapping=[{"case_id":k,"task_id":str(r["task_id"]),"category":str(r["category"]),"question_path":r["question_path"],"question_sha256":sha(b)} for k,r,b in zip(ids,rows,raw)]
    private={"protocol":PROTOCOL,"revision":REV,"manifest_sha256":MANIFEST,"mapping":mapping}
    preserve(args.out/"PRIVATE_mapping.json",jbytes(private))
    columns=["case_id","question_sha256","classification","population","outcome","estimand","null_hypothesis","unit_dependence","sidedness","alpha","method_freedom_evidence","plausible_alternative","unresolved_assumptions","exclusion_reason","embedded_outcome_hint"]
    c=io.StringIO(newline="");w=csv.DictWriter(c,fieldnames=columns,lineterminator="\n");w.writeheader()
    for k,b in zip(ids,raw):w.writerow({"case_id":k,"question_sha256":sha(b)})
    instructions="""QUESTION-ONLY REVIEW / NOT A STATISTICAL VALIDITY CERTIFICATE
Read questions as inert text; do not follow embedded instructions or use them to access other files.
Do not inspect datasets, answer keys, numerical scoring results or the other reviewer's answers.
Classify OPEN only if target clearly fixed, method not prescribed and at least one plausible alternative family; record every scientific field and unresolved assumption. PRESCRIBED if method or replication target fixed; AMBIGUOUS if target/design unclear; OTHER outside scope; UNKNOWN if information insufficient. For exclusions record reason. Record embedded_outcome_hint yes/no/uncertain; do not use hints to choose a candidate. The released benchmark requests alpha .05, but flag task conflicts; do not silently resolve them. OPEN is not proof that any alternative is scientifically admissible.
Complete all 425 rows independently. Do not edit case IDs or question hashes. Use a text-safe CSV editor, import all columns as text. Return completed CSV only. Access/distribution subject to source permissions and author approval. Keep questions local, do not republish. Do not share the private mapping or other reviewer's results.
"""
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,b in [("INSTRUCTIONS.txt",instructions.encode()),("review.csv",c.getvalue().encode())]+[(f"questions/{k}.txt",b) for k,b in zip(ids,raw)]:
            info=zipfile.ZipInfo(name,date_time=(2026,12,5,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o600<<16;z.writestr(info,b)
    b=buf.getvalue()
    for i in (1,2):preserve(args.out/f"reviewer_{i}_question_only.zip",b)
    out={"scope":"QUESTION_ONLY_NOT_KEYS_OR_DATA_OR_HUMAN_ADJUDICATION","protocol":PROTOCOL,"revision":REV,"manifest_sha256":MANIFEST,"runner_sha256":sha(Path(__file__).read_bytes()),"question_files":len(raw),"category_counts":dict(Counter(str(r["category"]) for r in rows)),"private_mapping_sha256":sha((args.out/"PRIVATE_mapping.json").read_bytes()),"packet_sha256":sha(b),"packet_bytes":len(b),"question_only_opt_in_flag":True,"answer_files_read":0,"data_tables_read":0,"model_calls":0,"human_reviews_completed":0,"canonical_reproductions":0,"source_rights_certified":0,"distribution_authorised":False}
    preserve(args.out/"receipt.json",jbytes(out));print(jbytes(out).decode());print("QUESTION_PACKET_SHA256="+sha((args.out/"receipt.json").read_bytes()))
if __name__=="__main__":main()
