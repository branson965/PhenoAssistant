"""Validate returned question-only reviews; never access benchmark keys or tables."""
import argparse,csv,hashlib,io,json,zipfile
from pathlib import Path
from collections import Counter
from itertools import product
RECEIPT="c6ef6250bb566243eb6ea7ad8ae480b85a3c117a914322bb2241578169750c18"
MAPPING="cae5d1b9c2d3aba7798eeebdd6842e96afa02865125d0744e4225dd23185f4d4"
PACKET="de24c14576fdb14b44bcac44f05d66af4d0d1c601763b25288a55c9fb642c231"
LABELS=("OPEN","PRESCRIBED","AMBIGUOUS","OTHER","UNKNOWN")
FIELDS=("case_id","question_sha256","classification","population","outcome","estimand","null_hypothesis","unit_dependence","sidedness","alpha","method_freedom_evidence","plausible_alternative","unresolved_assumptions","exclusion_reason","embedded_outcome_hint")
def need(x,m):
    if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,digest):
    b=p.read_bytes();need(sha(b)==digest,"hash mismatch: "+p.name);return b
def csvrows(b,fields):
    reader=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""))
    need(tuple(reader.fieldnames or ())==fields,"CSV schema")
    rows=list(reader)
    need(all(None not in r and all(isinstance(v,str) for v in r.values()) for r in rows),"malformed CSV")
    return rows
def validate(raw,expected):
    rows=csvrows(raw,FIELDS)
    need(len(rows)==len(expected) and len({r["case_id"] for r in rows})==len(expected),"review coverage")
    for r in rows:
        k=r["case_id"];need(k in expected and r["question_sha256"]==expected[k],"identity "+k)
        need(r["classification"] in LABELS,"classification "+k)
        need(r["embedded_outcome_hint"] in ("yes","no","uncertain"),"hint flag "+k)
        if r["classification"]=="OPEN":
            need(all(r[f].strip() for f in FIELDS[3:13]),"missing OPEN evidence "+k)
        else:need(r["exclusion_reason"].strip(),"missing exclusion reason "+k)
    return {r["case_id"]:r for r in rows}
def preserve(p,b):
    if p.exists():need(p.read_bytes()==b,"previous output differs: "+p.name)
    else:
        with p.open("xb") as f:f.write(b)
def main():
    a=argparse.ArgumentParser();a.add_argument("root",type=Path);a.add_argument("--reviewer1",type=Path);a.add_argument("--reviewer2",type=Path);a.add_argument("--attest-independent-reviewers",action="store_true");args=a.parse_args()
    root=args.root;checked(root/"receipt.json",RECEIPT)
    m=json.loads(checked(root/"PRIVATE_mapping.json",MAPPING))
    expected={r["case_id"]:r["question_sha256"] for r in m["mapping"]}
    need(len(expected)==425 and set(expected)=={f"Q{i:04d}" for i in range(1,426)},"mapping coverage")
    for i in (1,2):
        b=checked(root/f"reviewer_{i}_question_only.zip",PACKET)
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            names={"INSTRUCTIONS.txt","review.csv"}|{f"questions/{k}.txt" for k in expected}
            need(len(z.namelist())==len(names) and set(z.namelist())==names,"packet members")
            blank=csvrows(z.read("review.csv"),FIELDS)
            need(len(blank)==425 and len({r["case_id"] for r in blank})==425,"blank coverage")
            for r in blank:
                k=r["case_id"];need(k in expected and r["question_sha256"]==expected[k] and not any(r[f] for f in FIELDS[2:]),"blank identity")
            for k,v in expected.items():need(sha(z.read(f"questions/{k}.txt"))==v,"question hash "+k)
    print("QUESTION_PACKET_INTEGRITY_PASS=true QUESTIONS=425",flush=True)
    if not args.reviewer1 and not args.reviewer2:
        print("HUMAN_REVIEWS_NOT_INGESTED=true");return
    need(args.reviewer1 and args.reviewer2 and args.attest_independent_reviewers,"two returned reviews and author attestation required")
    need(args.reviewer1.resolve()!=args.reviewer2.resolve(),"separate review files required")
    raw=[p.read_bytes() for p in (args.reviewer1,args.reviewer2)]
    x,y=[validate(b,expected) for b in raw]
    counts=Counter((x[k]["classification"],y[k]["classification"]) for k in expected)
    agree=sum(counts[l,l] for l in LABELS);n=len(expected)
    pe=sum(sum(counts[l,j] for j in LABELS)*sum(counts[j,l] for j in LABELS) for l in LABELS)/(n*n)
    kappa=(agree/n-pe)/(1-pe) if pe<1 else None
    out=root/"adjudication";out.mkdir(mode=0o700,exist_ok=True)
    for i,b in enumerate(raw,1):preserve(out/f"reviewer_{i}_locked.csv",b)
    fields=("case_id","question_sha256","reviewer_1_class","reviewer_2_class","classification","adjudication_reason","source_group_verified","source_rights_verified","canonical_specification_status")
    c=io.StringIO(newline="");w=csv.DictWriter(c,fieldnames=fields,lineterminator="\n");w.writeheader()
    for k in sorted(expected):w.writerow({"case_id":k,"question_sha256":expected[k],"reviewer_1_class":x[k]["classification"],"reviewer_2_class":y[k]["classification"]})
    preserve(out/"adjudication_blank.csv",c.getvalue().encode())
    receipt={"scope":"REVIEW_INTAKE_NOT_SCIENTIFIC_VALIDITY_OR_RIGHTS_CERTIFICATION","packet_receipt":RECEIPT,"review_sha256":[sha(b) for b in raw],"author_attested_independence":True,"identical_review_bytes":raw[0]==raw[1],"tasks":n,"agreement_count":agree,"agreement_fraction":agree/n,"kappa":kappa,"confusion":{l:{j:counts[l,j] for j in LABELS} for l in LABELS},"both_open":counts["OPEN","OPEN"],"either_open":sum(counts[l,j] for l,j in product(LABELS,repeat=2) if l=="OPEN" or j=="OPEN"),"adjudicated_tasks":0,"verified_source_groups":0,"canonical_reproductions":0,"answer_files_read":0,"data_tables_read":0}
    b=(json.dumps(receipt,indent=2,allow_nan=False)+"\n").encode();preserve(out/"intake.receipt.json",b);print(b.decode());print("REVIEW_INTAKE_SHA256="+sha(b))
if __name__=="__main__":main()
