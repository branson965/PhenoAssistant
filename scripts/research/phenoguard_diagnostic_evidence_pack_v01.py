"""Internal research preparation only. No prospective access or protocol release.
Run evidence (existing aggregate reports) and selftest (synthetic records).
No new fitting, inference, model loading, data acquisition, or paid calls.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
ST=ROOT/"data/_staging"
SOURCES={
 "exposure":("phenoguard_exposure_exclusion_receipt_v0.1.json","177db3cba1126dd7025af210a0c6d21f1117afc44ae795f80292c3ec17bd527a"),
 "comparators":("phenoguard_measurement_probe_v0.1/conventional_comparators_v0.1.json","18bcaf43dc98805b9dd89b200652b6eeafbf78fc76879d4cb10015826a1689e5"),
 "credibility":("phase8_saved_prediction_credibility_v0.1.json","cbad6b8514cc18b6472d66d52aa86a6c5d1da958189be4eed84043379b77bda4"),
 "diagnostics":("phase8_task_conditioned_diagnostics_v0.1.json","e2015e2f72b76cdfe977aef5e54cf2cc890c4974486b2f5e8e0530f6194c55c1"),
}
def read(name):
    path,digest=SOURCES[name]
    b=(ST/path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=digest:
        raise ValueError("source drift: "+name)
    return json.loads(b)

def score(rows, expected_ids, area_tol, count_tol):
    """One specimen/endpoint per row, positive reference pixel area.
    Area tolerance relative to reference pixels; count absolute.
    States: OK, ABSTAIN, FAILED. Missing/failure retained in denominators.
    This is a generic scoring helper, NOT the frozen scientific protocol.
    """
    if not math.isfinite(area_tol) or not math.isfinite(count_tol) or min(area_tol,count_tol)<0:
        raise ValueError("invalid tolerance")
    expected=set(expected_ids)
    if not expected or len(expected)!=len(expected_ids):
        raise ValueError("invalid expected inventory")
    seen=set()
    joint=dict(both_within=0,area_only_within=0,count_only_within=0,neither_within=0,not_both_reported=0)
    tasks={k:dict(reports=0,within=0,errors=0,abstained=0,failed=0,abs_errors=[]) for k in ("area","count")}
    def finite(v):
        return type(v) in (int,float) and math.isfinite(v)
    for row in rows:
        ident=row["id"]
        if ident not in expected or ident in seen:
            raise ValueError("duplicate/unregistered specimen")
        seen.add(ident)
        ref=row["reference"]
        if not finite(ref["area"]) or ref["area"]<=0 or not finite(ref["count"]) or ref["count"]<0 or ref["count"]%1:
            raise ValueError("invalid reference; adjudicate before outcome scoring")
        within=[]
        for k in tasks:
            cell=row[k]; t=tasks[k]; state=cell["state"]
            if state in ("ABSTAIN","FAILED"):
                if cell.get("value") is not None: raise ValueError("nonreport contains value")
                t["abstained" if state=="ABSTAIN" else "failed"]+=1
                within.append(None)
                continue
            if state!="OK" or not finite(cell.get("value")) or cell["value"]<0:
                raise ValueError("invalid report")
            # A regression point estimate may be fractional count, but this
            # helper evaluates reported scientific counts, which are integral.
            if k=="count" and cell["value"]%1: raise ValueError("noninteger count report")
            err=abs(cell["value"]-ref[k])
            tol=area_tol*ref[k] if k=="area" else count_tol
            good=err<=tol
            t["reports"]+=1; t["within"]+=int(good); t["errors"]+=int(not good);t["abs_errors"].append(err)
            within.append(good)
        a,c=within
        label="not_both_reported" if a is None or c is None else ("both_within" if a and c else "area_only_within" if a else "count_only_within" if c else "neither_within")
        joint[label]+=1
    if seen!=expected: raise ValueError("missing terminal records")
    n=len(expected)
    for t in tasks.values():
        es=t.pop("abs_errors")
        assert t["reports"]+t["abstained"]+t["failed"]==n
        t["coverage"]=t["reports"]/n
        t["risk_among_reports"]=t["errors"]/t["reports"] if t["reports"] else None
        t["correct_report_fraction"]=t["within"]/n
        t["mae_among_reports"]=sum(es)/len(es) if es else None
    paired=n-joint["not_both_reported"]
    discord=joint["area_only_within"]+joint["count_only_within"]
    return {"n":n,"joint":joint,"paired_reports":paired,
            "discordant_reports":discord,"discordance_among_paired_reports":discord/paired if paired else None,
            "discordant_report_fraction_all_attempts":discord/n,"tasks":tasks}

def selftest():
    def row(i,a,c):
        def cell(v): return {"state":"ABSTAIN" if v is None else "FAILED" if v=="fail" else "OK","value":None if v in (None,"fail") else v}
        return {"id":i,"reference":{"area":100,"count":10},"area":cell(a),"count":cell(c)}
    rows=[row(0,110,12),row(1,100,13),row(2,111,10),row(3,111,13),row(4,None,"fail")]
    result=score(rows,list(range(5)),.1,2)
    assert list(result["joint"].values())==[1,1,1,1,1]
    assert result["discordance_among_paired_reports"]==.5
    assert result["tasks"]["area"]["coverage"]==.8
    assert result["tasks"]["count"]["risk_among_reports"]==.5
    assert result["tasks"]["count"]["correct_report_fraction"]==.4
    empty=score([row(0,None,None)],[0],.1,2)
    assert empty["tasks"]["area"]["risk_among_reports"] is None
    assert empty["discordance_among_paired_reports"] is None
    for rr,ids in [(rows[:-1],list(range(5))),(rows+[rows[0]],list(range(5))),([row(0,100,10.5)],[0]),([row(0,-1,10)],[0])]:
        try: score(rr,ids,.1,2)
        except ValueError: pass
        else: raise AssertionError("invalid input accepted")
    print("SYNTHETIC_SCORING_SELFTEST_PASS=true")

def main():
    os.umask(0o077)
    if not __debug__: raise RuntimeError("assertions must be enabled")
    selftest()
    exposure=read("exposure"); c=read("comparators"); d=read("diagnostics"); r=read("credibility")
    assert len(exposure["candidate_groups"])==253 and len(exposure["excluded_groups"])==65
    assert not exposure["test_split_assigned"] and not exposure["checkpoint_training_overlap_cleared"]
    assert c["original_replay_pass"] and c["selection_invariance_pass"]
    assert not c["held_out_data_accessed"]
    assert d["scope"]=="EXPLORATORY_TASK_SPECIFIC_ERROR_DISCORDANCE_NOT_AGENT_EFFICACY"
    risk_path=ST/"phase8_task_risk_conventional_baseline_v0.1.json"
    rb=risk_path.read_bytes(); risk=json.loads(rb)
    assert risk["task_diagnostics_sha256"]==SOURCES["diagnostics"][1]
    assert risk["source_report_sha256"]==d["source_report_sha256"]
    assert risk["scope"]=="EXPLORATORY_GROUPED_OUT_OF_FOLD_CONVENTIONAL_BASELINE_NOT_INDEPENDENT_VALIDATION"
    assert all(z["gpu_calls"]==z["provider_calls"]==0 for z in (exposure,c,d,r,risk))
    summary={
      "scope":"EXISTING_DEVELOPMENT_EVIDENCE_ONLY",
      "source_hashes":{k:v[1] for k,v in SOURCES.items()},
      "risk_report_observed_sha256":hashlib.sha256(rb).hexdigest(),
      "risk_hash_previously_pinned_in_this_pack":False,
      "candidate_plants":253,"excluded_plants":65,
      "probe_controls":c["summary"],
      "routing":r["species_lookup_vs_constant_and_oracle"],
      "task_discordance_by_source":{k:v["threshold_grid"] for k,v in d["groups"].items()},
      "pooled_task_discordance":d["pooled_descriptive"]["threshold_grid"],
      "temporal":d["arabidopsis_projected_pixel_and_visible_instance_change"],
      "conventional_risk_coverage":{k:risk[k]["curves"] for k in ("potato_leave_tray_out","arabidopsis_leave_genotype_out")},
      "synthetic_scoring_selftest_pass":True,"scientific_tolerances_approved":False,
      "new_inference":False,"new_fitting":False,"held_out_data_accessed":False,
      "gpu_calls":0,"provider_calls":0}
    out=ST/"phenoguard_diagnostic_evidence_pack_v0.1.json"
    payload=json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if out.exists():
        if out.read_text()!=payload: raise ValueError("existing pack differs")
    else:
        with out.open("x") as f: f.write(payload)
    print("EVIDENCE_PACK_SHA256="+hashlib.sha256(out.read_bytes()).hexdigest())
    # Compact stdout: all sensitivity grids and curves retained in receipt.
    print(json.dumps({"routing":summary["routing"],
      "area10_count2_by_source":{k:v["area_le_0.1_count_le_2"] for k,v in summary["task_discordance_by_source"].items()},
      "early_late":summary["temporal"]["early_to_late"],
      "risk_at_75pct":{k:v["0.75"] for k,v in summary["conventional_risk_coverage"].items()},
      "risk_report_observed_sha256":summary["risk_report_observed_sha256"]},indent=2))
    print("PHENOGUARD_DIAGNOSTIC_EVIDENCE_PACK_PASS=true")

if __name__=="__main__": main()
