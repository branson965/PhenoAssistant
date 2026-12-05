"""Sorghum multiview feasibility, internal AI-assisted research.
Fixed development cohort only; train from scratch, five plant-group folds.
No pretrained checkpoint, no provider calls, no test release. Full public
archive acquired but only development JPG members decoded. Ordinary regression
and aggregation baselines, NOT proposed novel method or biological validation.
"""
from pathlib import Path
from collections import defaultdict
import csv,hashlib,json,os,sys,tarfile,io,re,urllib.request,urllib.parse,itertools
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.research import phenoguard_paired_annotation_feasibility_v06 as a
ST=ROOT/"data/_staging"
OUT=ST/"phenoguard_sorghum_multiview_dev_v0.1"
PRE=a.OUT/"receipt.json"
PIN="c855eecbaed2819bedf58446a9812f37bcbb05c8f7e55eba9801d31cee01de3a"
ASHA="3e7d9dd0cb3696677c629ac4cd86c44938a9e3d72be27ee82326bc0571e6efe9"
CSV_SHA="97ec35085eddf5314da5c51192dd76884ae3ee0d8fb28695f42c7100ec2afb24"
ARCH_SIZE=453208064
ARCH_MD5="62f6acc899b8c69afabd18438399baae"
ANGLES=[0,36,72,108,144]
CFG={"scope":"EXPOSED_DEVELOPMENT_ONLY","seed":20261203,"folds":5,"epochs":20,"batch":64,"lr":.001,"resolution":[128,128],"angles":ANGLES,"plants":55,"days":856,"views":4280,"fixed_view":108,
 "primary_screen":{"all_view_mean_mse_reduction_vs_fixed108_min":.1,"oracle_single_view_mse_reduction_vs_all_mean_min":.2},
 "notes":["Gate is exploratory headroom, not novelty. Published total counts may be propagated.","Oracle uses references, not deployable. Per-day samples are dependent within plants.","Fixed model architecture and no early stopping or hyperparameter selection. Not a reproduction of published Miao CNN.","No physical observability claim: tip visibility only one angle. Low disagreement can coexist with shared errors; known phenomenon."]}
need,write=a.need,a.write
def digest(p,alg="sha256"):
    h=hashlib.new(alg)
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def read(p,h):
    need(digest(p)==h,"hash drift "+str(p));return json.loads(p.read_text())
def fold_map(plants):
    ordered=sorted(set(plants),key=lambda p:hashlib.sha256(("sorghum-model-fold-v1:"+p).encode()).hexdigest())
    return {p:i%5 for i,p in enumerate(ordered)}
def inventory():
    need(digest(Path(a.__file__))==ASHA,"audit source drift")
    r=read(PRE,PIN)
    need(r["all_source_replays_pass"] and not r["confirmatory_release"],"source scope")
    z=r["sources"]["sorghum_count"];need(z["state"]=="DEVELOPMENT_ANNOTATION_AUDITED" and z["csv_sha256"]==CSV_SHA,"count source")
    need(all(any(a.open_rights(e.get(k,"")) for k in ("rightsUri","rightsIdentifier")) for e in z["rights"]["rightsList"]) and z["rights"]["rightsList"],"reuse rights")
    p=a.CACHE/"sorghum_leaf_number.csv";need(digest(p)==CSV_SHA,"CSV drift")
    by=defaultdict(list)
    with p.open(encoding="utf-8-sig",newline="") as f:
        rr=csv.DictReader(f,delimiter="\t");need(rr.fieldnames==a.HEADERS["sorghum_count"],"header")
        for row in rr:
            m=a.parse_name(row["fn"])
            if not a.dev("sorghum",m["plant"]):continue
            ang=int(m["angle"]);need(ang==a.integer(row["angle"]),"angle mismatch")
            fn=row["fn"].replace(chr(92),"/").rsplit("/",1)[-1]
            by[(m["plant"],m["day"])].append({"filename":fn,"plant":m["plant"],"day":m["day"],"angle":ang,"count":a.integer(row["ln"])})
    need(len(by)==856 and len({k[0] for k in by})==55,"cohort drift")
    items=[]
    for k,rs in sorted(by.items()):
        need(sorted(x["angle"] for x in rs)==ANGLES and len({x["count"] for x in rs})==1,"reference consistency")
        items.extend(sorted(rs,key=lambda x:x["angle"]))
    need(len(items)==4280 and len({x["filename"] for x in items})==4280,"image keys")
    fm=fold_map([x["plant"] for x in items])
    return items,fm
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl)
        need(u.scheme=="https" and not u.username and u.hostname in ("ndownloader.figshare.com","ndownloader.figsh.com","44c1cec316ec56bca76dfd65d2882b20.r2.cloudflarestorage.com"),"archive redirect host "+str(u.hostname))
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def stage():
    from PIL import Image
    need(not OUT.exists(),"preserve prior run")
    rows,fm=inventory();OUT.mkdir(mode=0o700)
    write(OUT/"plan.json",{"config":CFG,"script_sha256":digest(Path(__file__)),"annotation_receipt_sha256":PIN,"rows":rows,"fold_by_plant":fm})
    arch=OUT/"sorghum_leaf_number.tar"
    op=urllib.request.build_opener(Redirect())
    req=urllib.request.Request("https://ndownloader.figshare.com/files/24984041",headers={"User-Agent":"PhenoGuard-academic-development/1.0"})
    h=hashlib.md5();n=0
    with op.open(req,timeout=120) as src,arch.open("xb") as dst:
        while True:
            b=src.read(1024*1024)
            if not b:break
            n+=len(b);need(n<=ARCH_SIZE,"archive cap");dst.write(b);h.update(b)
    need(n==ARCH_SIZE and h.hexdigest()==ARCH_MD5,"archive integrity")
    wanted={x["filename"]:i for i,x in enumerate(rows)};seen=set()
    X=np.empty((len(rows),128,128,3),np.uint8);image_hash={}
    with tarfile.open(arch,mode="r:*") as tar:
        for m in tar:
            name=m.name.rsplit("/",1)[-1]
            if name not in wanted:continue
            need(m.isfile() and name not in seen and 0<m.size<=20*1024*1024,"selected member invalid")
            with tar.extractfile(m) as f:b=f.read()
            need(len(b)==m.size,"member length")
            with Image.open(io.BytesIO(b)) as im:
                need(im.format=="JPEG" and im.getexif().get(274,1)==1,"image format/orientation")
                X[wanted[name]]=np.asarray(im.convert("RGB").resize((128,128),Image.Resampling.BILINEAR))
            seen.add(name);image_hash[name]=hashlib.sha256(b).hexdigest()
    need(seen==set(wanted),"missing selected images: "+str(len(set(wanted)-seen)))
    np.save(OUT/"images.npy",X,allow_pickle=False)
    write(OUT/"stage.json",{"plan_sha256":digest(OUT/"plan.json"),"archive_sha256":digest(arch),"images_sha256":digest(OUT/"images.npy"),"selected_image_sha256":image_hash,"decoded":len(seen),"reserved_images_decoded":0,"archive_full_file_exposure":True,"provider_calls":0})
    print("SORGHUM_STAGE_SHA256="+digest(OUT/"stage.json"));print("SORGHUM_STAGE_COMPLETE=true")
def features(x):
    # Fixed foreground proxy and spatial colour/texture descriptors. No
    # learned segmentation, no date, genotype or plant identifier.
    f=x.astype(np.float32)/255
    green=np.maximum(0,f[:,:,:,1]-.5*(f[:,:,:,0]+f[:,:,:,2]))
    mask=(green>.04).astype(np.float32)
    v=[f.mean((1,2)),f.std((1,2)),green.mean((1,2))[:,None],mask.mean((1,2))[:,None]]
    for arr in (green,mask):
        v.append(arr.reshape(len(x),4,32,4,32).mean((2,4)).reshape(len(x),16))
    return np.concatenate(v,1).astype(float)
def ridge(x,y,z):
    mu=x.mean(0);sd=x.std(0);sd=np.where(sd>1e-8,sd,1)
    xx=np.c_[np.ones(len(x)),(x-mu)/sd];zz=np.c_[np.ones(len(z)),(z-mu)/sd]
    return zz@np.linalg.solve(xx.T@xx+np.diag([0.]+[1.]*x.shape[1]),xx.T@y)
def train():
    import torch
    from torch import nn
    need(os.environ.get("SLURM_JOB_ID") and torch.cuda.is_available(),"GPU allocation")
    need(not (OUT/"predictions.json").exists() and not (OUT/"score.json").exists(),"preserve predictions")
    st=json.loads((OUT/"stage.json").read_text())
    p=read(OUT/"plan.json",st["plan_sha256"])
    rows,fm=inventory()
    need(p["config"]==CFG and p["script_sha256"]==digest(Path(__file__)) and p["rows"]==rows and p["fold_by_plant"]==fm and st["decoded"]==4280 and st["reserved_images_decoded"]==0,"plan drift")
    need(digest(OUT/"images.npy")==st["images_sha256"],"array hash")
    x=np.load(OUT/"images.npy",allow_pickle=False);need(x.shape==(4280,128,128,3) and x.dtype==np.uint8,"array schema")
    y=np.array([z["count"] for z in rows],np.float32);fold=np.array([fm[z["plant"]] for z in rows])
    feat=features(x);data=torch.from_numpy(x.transpose(0,3,1,2)).float().div_(255)
    yt=torch.from_numpy(y);preds={k:np.full(len(y),np.nan) for k in ("cnn","ridge","train_mean")}
    torch.backends.cudnn.benchmark=False
    def model():
        layers=[];c=3
        for d in (16,32,64,96):
            layers.extend([nn.Conv2d(c,d,3,padding=1),nn.BatchNorm2d(d),nn.ReLU(),nn.MaxPool2d(2)]);c=d
        return nn.Sequential(*layers,nn.AdaptiveAvgPool2d((4,4)),nn.Flatten(),nn.Linear(96*16,64),nn.ReLU(),nn.Linear(64,1))
    for f in range(5):
        tr=np.flatnonzero(fold!=f);te=np.flatnonzero(fold==f);need(len(tr)>0 and len(te)>0,"empty fold")
        need(not {rows[i]["plant"] for i in tr}&{rows[i]["plant"] for i in te},"plant leakage")
        seed=CFG["seed"]+f;torch.manual_seed(seed);torch.cuda.manual_seed_all(seed);rng=np.random.default_rng(seed)
        net=model().cuda();opt=torch.optim.AdamW(net.parameters(),lr=CFG["lr"]);loss_fn=nn.MSELoss()
        mean=float(y[tr].mean());scale=max(1.,float(y[tr].std()))
        for epoch in range(CFG["epochs"]):
            net.train();losses=[]
            for ix in np.array_split(rng.permutation(tr),int(np.ceil(len(tr)/CFG["batch"]))):
                opt.zero_grad();pr=net(data[ix].cuda()).flatten()
                loss=loss_fn(pr,(yt[ix].cuda()-mean)/scale)
                need(bool(torch.isfinite(loss)),"nonfinite loss")
                loss.backward();opt.step();losses.append(float(loss.detach().cpu()))
            if (epoch+1)%5==0:print("FOLD",f,"EPOCH",epoch+1,"LOSS",float(np.mean(losses)),flush=True)
        net.eval()
        with torch.inference_mode():
            for ix in np.array_split(te,int(np.ceil(len(te)/CFG["batch"]))):
                preds["cnn"][ix]=np.maximum(0,net(data[ix].cuda()).flatten().cpu().numpy()*scale+mean)
        preds["ridge"][te]=np.maximum(0,ridge(feat[tr],y[tr],feat[te]))
        preds["train_mean"][te]=mean
    need(all(np.isfinite(v).all() for v in preds.values()),"prediction completeness")
    write(OUT/"predictions.json",{"scope":CFG["scope"],"plan_sha256":st["plan_sha256"],"stage_sha256":digest(OUT/"stage.json"),"script_sha256":digest(Path(__file__)),"torch":torch.__version__,"job_id":os.environ["SLURM_JOB_ID"],"rows":[{"filename":r["filename"],"fold":int(fold[i]),"predictions":{k:float(v[i]) for k,v in preds.items()}} for i,r in enumerate(rows)]})
    print("SORGHUM_PREDICTION_SHA256="+digest(OUT/"predictions.json"))
def metrics(y,p):
    e=p-y;return {"mae":float(np.mean(abs(e))),"mse":float(np.mean(e**2)),"within_one_leaf":float(np.mean(abs(e)<=1))}
def score():
    rows,fm=inventory();p=json.loads((OUT/"predictions.json").read_text());st=json.loads((OUT/"stage.json").read_text())
    need(p["stage_sha256"]==digest(OUT/"stage.json") and p["script_sha256"]==digest(Path(__file__)) and p["plan_sha256"]==st["plan_sha256"],"prediction binding")
    need(len(p["rows"])==len(rows) and all(z["filename"]==r["filename"] and z["fold"]==fm[r["plant"]] for z,r in zip(p["rows"],rows)),"prediction inventory")
    y=np.array([r["count"] for r in rows],float).reshape(-1,5)
    need(np.all(y==y[:,[0]]),"reference mismatch");y=y[:,0]
    plants=np.array([r["plant"] for r in rows[::5]])
    result={}
    for model in ("cnn","ridge","train_mean"):
        v=np.array([r["predictions"][model] for r in p["rows"]]).reshape(-1,5)
        need(np.isfinite(v).all(),"nonfinite prediction")
        mean=v.mean(1);oracle=v[np.arange(len(v)),np.argmin(abs(v-y[:,None]),axis=1)]
        fixed=v[:,3];single=float(np.mean((v-y[:,None])**2));allm=float(np.mean((mean-y)**2));within=float(np.mean((v-mean[:,None])**2))
        need(abs(single-allm-within)<1e-8,"MSE decomposition")
        subsets={}
        for k in range(1,6):
            subsets[str(k)]=float(np.mean([np.mean((v[:,list(j)].mean(1)-y)**2) for j in itertools.combinations(range(5),k)]))
        low=np.ptp(v,axis=1)<=1
        risk=np.abs(mean-y)>2
        stats={"fixed108":metrics(y,fixed),"all_mean":metrics(y,mean),"all_median":metrics(y,np.median(v,1)),"all_max":metrics(y,v.max(1)),"oracle_single":metrics(y,oracle),
         "random_subset_mean_mse":subsets,"average_single_mse":single,"between_view_disagreement_component":within,"remaining_mean_error_component":allm,
         "low_disagreement_days":int(low.sum()),"low_disagreement_abs_error_gt2_days":int((low&risk).sum()),
         "all_same_side_wrong_gt2_days":int(((v-y[:,None]>2).all(1)|(v-y[:,None]<-2).all(1)).sum())}
        # Equal plant-weighted diagnostic rather than treating 856 days as independent.
        stats["plant_equal_mse"]={m:float(np.mean([np.mean((z[plants==g]-y[plants==g])**2) for g in sorted(set(plants))])) for m,z in (("fixed108",fixed),("all_mean",mean),("oracle_single",oracle))}
        b=stats["fixed108"]["mse"];o=stats["oracle_single"]["mse"]
        stats["criteria"]={"all_mean_improves_fixed108":b>0 and allm<=.9*b,"oracle_headroom":allm>0 and o<=.8*allm}
        stats["headroom_gate_pass"]=all(stats["criteria"].values())
        result[model]=stats
    out={"config":CFG,"predictions_sha256":digest(OUT/"predictions.json"),"results":result,"primary_model":"cnn","headroom_gate_pass":result["cnn"]["headroom_gate_pass"],"novelty_established":False,"independent_test":False,"actual_agent_evaluated":False}
    write(OUT/"score.json",out);print(json.dumps(out,indent=2));print("SORGHUM_SCORE_SHA256="+digest(OUT/"score.json"));print("SORGHUM_MULTIVIEW_COMPLETE=true")
def selftest():
    x=np.array([[1.,3.],[2.,4.]]);y=np.array([2.,2.]);m=x.mean(1)
    need(abs(np.mean((x-y[:,None])**2)-np.mean((m-y)**2)-np.mean((x-m[:,None])**2))<1e-12,"decomposition")
    need(len(set(fold_map([str(i) for i in range(55)]).values()))==5,"fold test")
    need(features(np.zeros((2,128,128,3),np.uint8)).shape==(2,40),"feature shape")
    print("SORGHUM_SELFTEST_PASS=true")
if __name__=="__main__":
    os.umask(0o077);selftest()
    need(not any(os.environ.get(k) for k in ("HF_TOKEN","OPENAI_API_KEY","OPENROUTER_API_KEY","WANDB_API_KEY")),"credential guard")
    need(len(sys.argv)==2 and sys.argv[1] in ("selftest","stage","train","score"),"mode")
    if sys.argv[1]=="stage":stage()
    elif sys.argv[1]=="train":train()
    elif sys.argv[1]=="score":score()
