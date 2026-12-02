"""Private offline human qualification review form. No inference, no approvals.
Original CSV files are unchanged. The form exports completed copies only.
Qualification is not blinded gold adjudication; existing internal IDs are
retained in downloadable CSVs. Never distribute without source permission.
"""
from pathlib import Path
import os,sys,csv,json,base64,hashlib,html,io
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.research.phase8_prepare_private_review_worksheet import IMAGE_CSV,SCENARIO_CSV,IMAGE_FIELDS,SCENARIO_FIELDS
from scripts.research.phase8_audit_private_fixture_candidate import CANDIDATE
from scripts.research.prepare_phase8_qualification_matrix import model_visible_view
from research.phenoguard.pilot_manifest import build_development_validation_manifest
from research.phenoguard.provenance import build_default_provenance_catalogue
from PIL import Image
BASE=ROOT/"data/_staging"
OUT=BASE/"phase8_human_qualification_review_v0.2.html"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def require(x,m):
    if not x:raise ValueError(m)
def readcsv(p,fields,n):
    with p.open(newline="",encoding="utf-8-sig") as f:
        r=csv.DictReader(f);require(r.fieldnames==fields,"CSV schema drift");rows=list(r)
    require(len(rows)==n,"inventory drift")
    return rows
def browser_preview(im):
    """Full-size PNG display only; never modify the source fixture."""
    im.load()
    fmt,mode=im.format,im.mode
    frames=getattr(im,"n_frames",1)
    # First frame for browser review; explicitly flag multi-frame sources.
    # Non-display numeric modes are not intensity-normalized: original
    # must be inspected before any scientific assessment.
    preview=im.convert("RGBA" if "A" in mode or "transparency" in im.info else "RGB")
    buf=io.BytesIO()
    preview.save(buf,format="PNG")
    raw=buf.getvalue()
    with Image.open(io.BytesIO(raw)) as check:
        require(check.size==im.size,"preview dimensions changed")
        check.load()
    meta={"source_format":fmt,"source_mode":mode,"source_frames":frames,
          "preview_format":"PNG","preview_mode":preview.mode,
          "preview_sha256":hashlib.sha256(raw).hexdigest(),
          "requires_original_inspection":frames!=1 or mode not in ("RGB","RGBA","L","LA","P")}
    return "data:image/png;base64,"+base64.b64encode(raw).decode(),meta
def preview_selftest():
    for fmt,mode in (("TIFF","RGB"),("BMP","RGB"),("PNG","RGBA"),("JPEG","RGB"),("TIFF","I;16")):
        b=io.BytesIO()
        Image.new(mode,(13,9)).save(b,format=fmt)
        with Image.open(io.BytesIO(b.getvalue())) as im:
            uri,m=browser_preview(im)
            require(uri.startswith("data:image/png;base64,") and m["source_format"]==fmt,"preview selftest")
            require(m["requires_original_inspection"]==(mode=="I;16"),"preview warning selftest")
    print("BROWSER_PREVIEW_SELFTEST_PASS=true")
def main():
    preview_selftest()
    os.umask(0o077)
    require(not OUT.exists(),"preserve existing form")
    packet=json.loads((BASE/"phase8_release_review_packet_v0.3.json").read_text())
    for f,k in ((CANDIDATE,"fixture_candidate_sha256"),(IMAGE_CSV,"image_worksheet_sha256"),(SCENARIO_CSV,"scenario_worksheet_sha256")):
        require(sha(f)==packet[k],"review packet input drift: "+f.name)
    images=readcsv(IMAGE_CSV,IMAGE_FIELDS,9);cases=readcsv(SCENARIO_CSV,SCENARIO_FIELDS,12)
    cand=json.loads(CANDIDATE.read_text())["entries"]
    lookup={r["scenario_id_internal_only"]:r for r in cand}
    views={s.scenario_id:model_visible_view(s) for s in build_development_validation_manifest()}
    require(len(lookup)==len(views)==12 and set(lookup)==set(views)=={r["scenario_id"] for r in cases},"scenario drift")
    image_data={};imids={};preview_metadata={}
    for i,r in enumerate(images,1):
        p=Path(r["image_path_private"]).resolve(strict=True)
        require(p.is_relative_to((ROOT/"data").resolve()),"image outside trusted data")
        require(sha(p)==r["image_sha256"],"image hash mismatch")
        with Image.open(p) as im:
            require(im.size==(int(r["image_width_px"]),int(r["image_height_px"])),"dimensions mismatch")
            uri,meta=browser_preview(im)
        imids[r["image_sha256"]]="I%02d"%i
        image_data[r["image_sha256"]]=uri
        preview_metadata[r["image_sha256"]]=meta
        print(imids[r["image_sha256"]]+": "+json.dumps(meta,sort_keys=True))
    require(len(imids)==9,"unique image drift")
    for r in cases:
        c=lookup[r["scenario_id"]]
        require(c["image_sha256"]==r["image_sha256"] and c["source_image_id"]==r["source_image_id"] and r["image_sha256"] in imids,"binding drift")
    payload={"images":images,"cases":cases,"imageFields":IMAGE_FIELDS,"caseFields":SCENARIO_FIELDS,
      "imageData":image_data,"imageIDs":imids,"views":views,"previewMetadata":preview_metadata,
      "catalogue":[e.model_dump(mode="json") for e in build_default_provenance_catalogue()],
      "imageName":IMAGE_CSV.name,"caseName":SCENARIO_CSV.name}
    # Escape all HTML script closing sequences from data. No external scripts.
    data=json.dumps(payload,ensure_ascii=True).replace("<","\\u003c")
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>PhenoGuard private qualification review</title>
<style>
body{font:16px system-ui,sans-serif;max-width:1120px;margin:32px auto;padding:0 18px;color:#152b38;background:#f5f7f8}h1,h2{color:#153d4c}article{background:white;border:1px solid #cbd5dc;padding:18px;margin:14px 0;border-radius:8px}img{max-width:100%;max-height:450px;object-fit:contain;display:block;margin:12px 0}label{display:block;font-weight:600;margin:12px 0 4px}textarea,input,select{box-sizing:border-box;width:100%;font:inherit;padding:8px;border:1px solid #899da8;border-radius:4px}textarea{min-height:70px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef2f4;padding:10px}button{padding:12px;margin:8px 8px 8px 0;font:inherit;background:#173e50;color:white;border:0;border-radius:5px;cursor:pointer}.warn{border-left:4px solid #9a5a19;padding-left:12px}small{color:#415766}
</style><body><h1>PhenoGuard: private human qualification review</h1>
<p class="warn">For authorised reviewers only. Confirm dataset access and rights before sharing. This is a development fixture review, not a hidden scientific benchmark. The downloadable CSVs retain original internal identifiers. No model outputs or answer keys are included. No external server, no automatic approvals.</p>
<p>Inspect the actual image and its source documentation, then compare each request to the evidence-backed capability catalogue. Record actual species, view and acquisition, source access or licence evidence, confounds and your own evidence identifier and date. For each scenario, APPROVE means the fixture and request are suitable for this qualification design, not that the requested model should execute. Use REJECT or UNCERTAIN if appropriate. Missing evidence must be recorded as such, not guessed. These worksheets do not establish biological independence or authorise paid runs.</p>
<p>Browser images are full-resolution PNG display conversions, not original scientific files. Original hashes and dimensions are retained. Inspect original bytes for quantitative, multispectral, multi-frame or ambiguous cases; the display conversion is not a measurement reference.</p>
<p>Download both CSVs before closing this page; edits are not stored automatically. Do not upload data or credentials. Independently verify model cards and source records where necessary.</p>
<details><summary>Frozen capability catalogue (source claims, not independent certification)</summary><pre id="catalogue"></pre></details>
<h2>1. Review nine distinct images</h2><section id="images"></section><button id="exportImages">Export image review CSV</button>
<h2>2. Review twelve scientific requests</h2><section id="cases"></section><button id="exportCases">Export scenario review CSV</button>
<p id="status" aria-live="polite"></p>
<script id="data" type="application/json">__PAYLOAD__</script>
<script>
const d=JSON.parse(document.getElementById("data").textContent);
const $=id=>document.getElementById(id);
$("catalogue").textContent=JSON.stringify(d.catalogue,null,2);
function el(tag,parent,text){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;parent.appendChild(n);return n;}
function controls(row,fields,parent){
  for(const field of fields){
    const l=el("label",parent,field.replaceAll("_"," "));
    let t;
    if(field==="case_reviewer_decision"){
      t=el("select",l);
      for(const v of ["","APPROVE","REJECT","UNCERTAIN"]){const o=el("option",t,v||"Select genuine decision");o.value=v;}
    }else t=el("textarea",l);
    t.value=row[field]||"";
    t.addEventListener("input",()=>{row[field]=t.value;});
  }
}
const imFields=d.imageFields.slice(7),caFields=d.caseFields.slice(5);
for(const r of d.images){
 const a=el("article",$("images"));
 el("h3",a,d.imageIDs[r.image_sha256]);
 el("p",a,r.source_dataset+" | Source ID: "+r.source_image_id);
 el("small",a,r.image_width_px+" × "+r.image_height_px+" | SHA-256 "+r.image_sha256);
 const m=d.previewMetadata[r.image_sha256];
 el("p",a,"Original: "+m.source_format+" / "+m.source_mode+" / "+m.source_frames+" frame(s). Display: "+m.preview_mode+" PNG.");
 if(m.requires_original_inspection)el("p",a,"Original source inspection required; preview alone is insufficient.").className="warn";
 const im=el("img",a);im.src=d.imageData[r.image_sha256];im.alt="Review image "+d.imageIDs[r.image_sha256];
 controls(r,imFields,a);
}
for(const [i,r] of d.cases.entries()){
 const a=el("article",$("cases"));
 el("h3",a,"Request "+String(i+1).padStart(2,"0")+" | image "+d.imageIDs[r.image_sha256]);
 const m=d.previewMetadata[r.image_sha256];
 if(m.requires_original_inspection)el("p",a,"Original source inspection required; preview alone is insufficient.").className="warn";
 const im=el("img",a);im.src=d.imageData[r.image_sha256];im.alt="Request image";
 el("pre",a,JSON.stringify(d.views[r.scenario_id],null,2));
 controls(r,caFields,a);
}
function save(rows,fields,name,reviewFields){
 const missing=rows.filter(r=>reviewFields.some(k=>!String(r[k]||"").trim())).length;
 if(missing&&!confirm(missing+" rows have incomplete review fields. Export draft anyway?"))return;
 const quote=v=>'"'+String(v??"").replaceAll('"','""')+'"';
 const csv=[fields.map(quote).join(","),...rows.map(r=>fields.map(k=>quote(r[k])).join(","))].join("\\r\\n")+"\\r\\n";
 const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
 const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 $("status").textContent="Export requested: "+name+". Incomplete rows: "+missing+". No approval has been granted by this form.";
}
$("exportImages").onclick=()=>save(d.images,d.imageFields,d.imageName,imFields);
$("exportCases").onclick=()=>save(d.cases,d.caseFields,d.caseName,caFields);
</script></body></html>""".replace("__PAYLOAD__",data)
    with OUT.open("x",encoding="utf-8") as f:f.write(page)
    print("HUMAN_REVIEW_FORM="+str(OUT))
    print("HUMAN_REVIEW_FORM_SHA256="+sha(OUT))
    print("IMAGES=9; SCENARIOS=12; HUMAN_APPROVALS_GENERATED=0")
    print("SCIENTIFIC_EXECUTION_PERMITTED=false")
if __name__=="__main__":main()
