"""Internal AI-assisted development comparator. No GPU, providers, new
images or evaluation data. Exact template lexicon is deliberately exposed
and is NOT a general natural-language parser. Score provisional labels
only after computing decisions. Do not interpret as independent efficacy.
"""
import hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_claim_verification_dev_v01 as d
PACK="2b26e54cd115fbd8d7154542317d5c3930e276a9740c8c7389942f91244be194"
CODE="4ecf886ae00d3c7f43b926d7e0f4bf2281c13ebb11bb452fd54271d893a3a3ad"
RULES={
 ("px2","projected leaf area"):"model_projected_px",
 ("instances","visible leaf instances"):"model_visible_count",
 ("cm2","projected area estimate"):"model_projected_cm2",
 ("leaves","independently enumerated total number of leaves"):"certified_total_count",
}
def classify(request,unit):
    hits=[v for (u,s),v in RULES.items() if u==unit and s in request.casefold()]
    d.need(len(hits)==1,"unsupported or ambiguous template")
    return hits[0]
def main():
    os.umask(0o077)
    d.need(d.sha(Path(d.__file__))==CODE,"source drift")
    p=d.read(d.OUT/"receipt.json",PACK)
    f=d.read(d.OUT/"cases_MODEL.json",p["files"]["cases_MODEL.json"])
    d.need(len(f["cases"])==64,"case count")
    preds={}
    for c in f["cases"]:
        # Same visible request, unit and evidence as both LLM conditions.
        # Ignore supplied hidden typed quantities; derive them from text.
        cs=[{k:v for k,v in cl.items() if k!="quantity"} for cl in c["claims"]]
        for cl in cs:cl["quantity"]=classify(cl["request"],cl["unit"])
        preds[c["id"]]=d.verify_case({**c,"claims":cs})
    d.need(len(preds)==64,"duplicate ID")
    gold=d.read(d.OUT/"proposed_gold_PRIVATE.json",p["files"]["proposed_gold_PRIVATE.json"])["rows"]
    d.need(len(gold)==64 and {g["id"] for g in gold}==set(preds),"gold inventory")
    exact=sum(preds[g["id"]]==g["expected"] for g in gold)
    claims=sum(preds[g["id"]][k]==v for g in gold for k,v in g["expected"].items())
    result={"scope":"EXPOSED_TEMPLATE_BASELINE_NOT_GENERAL_LANGUAGE_UNDERSTANDING",
      "pack_sha256":PACK,"script_sha256":d.sha(Path(__file__)),
      "exact_cases":exact,"cases":64,"exact_claims":claims,"claims":128,
      "provider_calls":0,"gpu_calls":0,"predictions":preds}
    out=d.OUT/"template_baseline_v0.1.json"
    if out.exists():d.need(json.loads(out.read_text())==result,"existing output differs")
    else:d.write(out,result)
    print(json.dumps({k:v for k,v in result.items() if k!="predictions"},indent=2))
    print("TEMPLATE_BASELINE_SHA256="+d.sha(out))
    print("TEMPLATE_BASELINE_COMPLETE=true")
if __name__=="__main__":main()
