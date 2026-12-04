"""StatLLM outcome-blind reviewer packet and eligibility reconciliation.
No model outputs, labels, reference code, scores or raw datasets read.
"""
import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

LABELS = ("ELIGIBLE","PRESCRIBED","NONINFERENTIAL","AMBIGUOUS","OTHER_EXCLUSION")
FIELDS = ["task_id","dataset_id","question","dataset_description","eligibility","estimand","null_hypothesis","observational_unit","method_freedom","sidedness","alpha","exclusion_reason","incidental_outcome_or_hint"]
NOTES = """StatLLM v1.0.3 outcome-blind eligibility review
Review all 207 rows independently in task-ID order. Do not consult machine labels, SAS code, model solutions, scores or raw data. Do not solve the task.
ELIGIBLE: identifiable estimand/null/unit, genuine method freedom, numerical inference, resolved alpha/sidedness.
PRESCRIBED: explicit method required. NONINFERENTIAL: no hypothesis-testing task.
AMBIGUOUS: unresolved design/estimand/null/alpha/sidedness. OTHER_EXCLUSION: explain.
For ELIGIBLE fill all six scientific fields. For exclusions record reason. Mark incidental numerical outcome or method hint yes/no/uncertain; do not use it as evidence.
Import CSV as literal text (disable spreadsheet formula interpretation for all columns); do not execute content. Keep ID and question columns unchanged. Save as reviewer_1_completed.csv or reviewer_2_completed.csv in UTF-8 CSV. Reviewers must not see each other's assessments until locked.
"""
def need(c,m):
    if not c: raise ValueError(m)
def sha(b): return hashlib.sha256(b).hexdigest()
def decode(b):
    try:return b.decode("utf-8-sig")
    except UnicodeDecodeError:return b.decode("latin-1")
def preserve(p,b):
    if p.exists():need(p.read_bytes()==b,"existing artifact differs: "+str(p))
    else:
        with p.open("xb") as f:f.write(b)
def csvbytes(fields,rows):
    s=io.StringIO(newline="");w=csv.DictWriter(s,fieldnames=fields);w.writeheader();w.writerows(rows);return s.getvalue().encode("utf-8")
def readcsv(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def load(root):
    raw=(root/"manifest.json").read_bytes();m=json.loads(raw)
    need(sha(raw)=="9c1f2c5a644f9a471abc7818548a442d3ef737bfd3962d09d500e1ec97827b9c","manifest mismatch")
    need(len(m["entries"])==272 and len(m["tasks"])==207,"manifest counts")
    for e in m["entries"]:
        b=(root/"texts"/e["name"]).read_bytes();need(sha(b)==e["sha256"],"text mismatch "+e["name"])
    return m
def prepare(root):
    m=load(root);out=root/"human_review";out.mkdir(exist_ok=True)
    rows=[{"task_id":t["task_id"],"dataset_id":t["dataset_id"],"question":decode((root/"texts"/t["pd"]).read_bytes()),"dataset_description":decode((root/"texts"/t["dd"]).read_bytes())} for t in m["tasks"]]
    b=csvbytes(FIELDS,rows);preserve(out/"instructions.txt",NOTES.encode())
    for i in (1,2):
        name="reviewer_%s_blank.csv"%i;preserve(out/name,b)
        dest=out/("reviewer_%s_packet.zip"%i)
        if not dest.exists():
            with zipfile.ZipFile(dest,"x",compression=zipfile.ZIP_DEFLATED) as z:
                z.write(out/name,name);z.write(out/"instructions.txt","instructions.txt")
    ids=sorted({t["dataset_id"] for t in m["tasks"]})
    preserve(out/"source_rights_register.csv",csvbytes(["dataset_id","original_source","rights_evidence_url","privacy_review","approved_use","reviewer","date"],[{"dataset_id":x} for x in ids]))
    print("BLIND_PACKETS_READY=true TASKS=207 SOURCE_GROUPS=65")
    print("PACKET_CSV_SHA256="+sha(b))
def validate(root,completed):
    baseline=readcsv(root/"human_review"/"reviewer_1_blank.csv")
    rows=readcsv(completed)
    need(len(rows)==len(baseline)==207,"must review all 207")
    for x,y in zip(rows,baseline):
        need(all(x[k]==y[k] for k in ("task_id","dataset_id","question","dataset_description")),"input changed task "+y["task_id"])
        need(x["eligibility"] in LABELS,"missing label task "+y["task_id"])
        need(x["incidental_outcome_or_hint"] in ("yes","no","uncertain"),"hint flag required")
        if x["eligibility"]=="ELIGIBLE":
            need(all(x[k].strip() for k in ("estimand","null_hypothesis","observational_unit","method_freedom","sidedness","alpha")),"incomplete eligible review")
        else:need(x["exclusion_reason"].strip(),"exclusion reason required")
    return rows
def reconcile(root):
    out=root/"human_review";a=out/"reviewer_1_completed.csv";b=out/"reviewer_2_completed.csv"
    aa=validate(root,a);bb=validate(root,b)
    fields=["task_id","dataset_id","reviewer_1_label","reviewer_2_label","scientific_fields_exact_agreement","adjudicated_eligibility","estimand","null_hypothesis","observational_unit","method_freedom","sidedness","alpha","reason","adjudicator"]
    rows=[]
    for x,y in zip(aa,bb):
        same=all(x[k].strip()==y[k].strip() for k in ("eligibility","estimand","null_hypothesis","observational_unit","method_freedom","sidedness","alpha"))
        row={"task_id":x["task_id"],"dataset_id":x["dataset_id"],"reviewer_1_label":x["eligibility"],"reviewer_2_label":y["eligibility"],"scientific_fields_exact_agreement":same}
        if x["eligibility"]==y["eligibility"] and x["eligibility"]!="ELIGIBLE":
            row.update(adjudicated_eligibility=x["eligibility"],reason="Independent matching exclusion labels; consult original reviewer reasons",adjudicator="RULE: concordant exclusion")
        rows.append(row)
    preserve(out/"adjudication_blank.csv",csvbytes(fields,rows))
    result={"reviewer_1_sha256":sha(a.read_bytes()),"reviewer_2_sha256":sha(b.read_bytes()),"tasks":207,"label_agreement":sum(x["eligibility"]==y["eligibility"] for x,y in zip(aa,bb)),"both_eligible":sum(x["eligibility"]==y["eligibility"]=="ELIGIBLE" for x,y in zip(aa,bb)),"adjudication_complete":False,"manual_adjudications_remaining":sum(not r.get("adjudicated_eligibility") for r in rows)}
    preserve(out/"review_lock.json",(json.dumps(result,indent=2)+"\n").encode())
    print(json.dumps(result,indent=2))
def gate(root):
    out=root/"human_review";lock=json.loads((out/"review_lock.json").read_text())
    for i in (1,2):need(sha((out/("reviewer_%s_completed.csv"%i)).read_bytes())==lock["reviewer_%s_sha256"%i],"review changed after lock")
    blank=readcsv(out/"adjudication_blank.csv");rows=readcsv(out/"adjudication_completed.csv")
    need(len(rows)==len(blank)==207,"incomplete adjudication")
    for r,b in zip(rows,blank):
        need(all(r[k]==b[k] for k in ("task_id","dataset_id","reviewer_1_label","reviewer_2_label","scientific_fields_exact_agreement")),"adjudication identity changed")
        need(r["adjudicated_eligibility"] in LABELS and r["adjudicator"].strip() and r["reason"].strip(),"incomplete adjudication")
        if r["adjudicated_eligibility"]=="ELIGIBLE":need(all(r[k].strip() for k in ("estimand","null_hypothesis","observational_unit","method_freedom","sidedness","alpha")),"incomplete adjudicated scientific fields")
    e=[r for r in rows if r["adjudicated_eligibility"]=="ELIGIBLE"];g=len({r["dataset_id"] for r in e})
    result={"eligible_tasks":len(e),"eligible_dataset_ids":g,"eligibility_logistical_gate":len(e)>=20 and g>=10,"reference_execution_gate":"PENDING","source_rights_gate":"PENDING","scientific_validity_gate":"PENDING","adjudication_sha256":sha((out/"adjudication_completed.csv").read_bytes())}
    preserve(out/"eligibility_receipt.json",(json.dumps(result,indent=2)+"\n").encode())
    print(json.dumps(result,indent=2))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","reconcile","gate"));p.add_argument("root",type=Path);a=p.parse_args();load(a.root);globals()[a.mode](a.root)
if __name__=="__main__":main()
