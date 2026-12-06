"""Public source metadata only and exact benchmark identifiers; no key/table downloads."""
import hashlib,json,sys,urllib.request,urllib.parse
from pathlib import Path
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=True)
M='cae5d1b9c2d3aba7798eeebdd6842e96afa02865125d0744e4225dd23185f4d4'
ids={'Q0214','Q0215','Q0216','Q0217','Q0227','Q0233','Q0273','Q0274','Q0353','Q0354','Q0357','Q0374'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x,m):
 if not x:raise RuntimeError(m)
b=(ROOT/'PRIVATE_mapping.json').read_bytes();need(sha(b)==M,'mapping hash')
m=json.loads(b);need(len(m['mapping'])==425,'mapping count')
leads=[{k:r[k] for k in ('case_id','task_id','question_path','question_sha256')} for r in m['mapping'] if r['case_id'] in ids];need(len(leads)==12 and {r['case_id'] for r in leads}==ids,'lead coverage')
def preserve(name,obj):
 p=OUT/name;b=(json.dumps(obj,indent=2,allow_nan=False)+'\n').encode()
 if p.exists():need(p.read_bytes()==b,'preserve previous result')
 else:
  with p.open('xb') as f:f.write(b)
 print(name,sha(b))
need(not (OUT/'source_metadata.receipt.json').exists(),'existing receipt must be preserved')
preserve('PRIVATE_reference_request_ids.json',{'revision':m['revision'],'scope':'DEVELOPMENT_LEADS_ONLY_NOT_ADJUDICATED','tasks':leads})
results=[]
for doi in ('10.7910/DVN/BRKDVQ','10.7910/DVN/NHIXNT'):
 url='https://dataverse.harvard.edu/api/datasets/:persistentId/?'+urllib.parse.urlencode({'persistentId':'doi:'+doi})
 rec={'doi':doi,'metadata_url':url,'status':'unavailable'}
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'Academic-metadata-audit/1.0','Accept':'application/json'})
  with urllib.request.urlopen(req,timeout=20) as f:raw=f.read(8_000_001)
  need(len(raw)<=8_000_000,'metadata size')
  o=json.loads(raw);need(o['status']=='OK','API status');v=o['data']['latestVersion']
  files=[]
  for x in v['files']:
   d=x['dataFile'];files.append({'id':d['id'],'name':x.get('label',d.get('filename')),'restricted':x.get('restricted'),'size':d.get('filesize'),'type':d.get('contentType'),'checksum':d.get('checksum')})
  rec.update(status='metadata_retrieved_not_rights_certified',metadata_sha256=sha(raw),version=[v.get('versionNumber'),v.get('versionMinorNumber')],version_state=v.get('versionState'),license=v.get('license'),terms_of_use=v.get('termsOfUse'),file_count=len(files),files=files)
 except Exception as e:rec['error_type']=type(e).__name__;rec['error']=str(e)[:300]
 results.append(rec)
preserve('source_metadata.receipt.json',{'scope':'PUBLIC_METADATA_ONLY','sources':results,'rights_certified':0,'payload_downloads':0,'keys_read':0,'tables_read':0})
print(json.dumps({'targeted_request_ids':leads,'sources':[{k:r.get(k) for k in ('doi','status','version','file_count','license','error_type')} for r in results]},indent=2))
