"""Pinned P-Bench evaluator parity using only synthetic filesystem fixtures."""
import hashlib
import importlib.util
import json
import math
import statistics
import sys
import tempfile
from pathlib import Path

BLOB="de1fade61c26cfabecba87d62b81386650e81d75"
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def put(p,o):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o))
def main():
    src,out=map(Path,sys.argv[1:]);assert not out.exists() and blob(src.read_bytes())==BLOB
    spec=importlib.util.spec_from_file_location("pinned_eval",src)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);tasks=root/"tasks";keys={"a/1":(.05,"reject","Easy"),"b/1":(.8,"fail_to_reject","Easy"),"c/1":(.01,"reject","Hard"),"d/1":(.2,"fail_to_reject","Hard")}
        put(root/"splits.json",{k:v[2] for k,v in keys.items()})
        for k,(p,d,_) in keys.items():put(tasks/k/"answer_key.json",{"p_value":p,"decision":d})
        runs=[root/("run"+str(i)) for i in range(3)]
        for p in runs:p.mkdir()
        def pred(i,k,c,p=None):
            x={"conclusion":c}
            if p is not None:x["p_value"]=p
            put(runs[i]/k/"result.json",{"predicted":x})
        pred(0,"a/1","Reject H0",.05);pred(1,"a/1","Reject H0",.001)
        pred(1,"b/1","Fail to reject H0",.8);pred(2,"b/1","Reject H0",.8)
        pred(0,"c/1","Reject H0",-1)
        p=runs[1]/"c/1"/"result.json";p.parent.mkdir(parents=True);p.write_text("{")
        pred(2,"c/1","Reject H0",.01)
        pred(0,"d/1","Fail to reject H0",.2);pred(1,"d/1","Fail to reject H0",.21);pred(2,"d/1","Fail to reject H0")
        report=m.evaluate(runs,tasks)
        expected={"Easy":([.5,1.,0.],[.5,.5,0.]),"Hard":([1.,.5,1.],[.5,.5,.5])}
        checks=0
        for split,(raw,strict) in expected.items():
            r=report[split]; assert r["n_tasks"]==2; checks+=1
            for name,values in (("raw",raw),("strict",strict)):
                assert r[name+"_per_run"]==values;checks+=1
                for k,v in ((name+"_pass_at_1",statistics.mean(values)),(name+"_pass_at_1_std",statistics.stdev(values)),(name+"_pass_at_3",1.)):
                    assert math.isclose(r[k],v,abs_tol=1e-12);checks+=1
        assert m.p_to_z(0)==m.p_to_z(2.2e-16) and m.p_to_z(1)==0;checks+=2
        for p in (-1,1.01,float("nan"),float("inf")):
            try:m.p_to_z(p)
            except ValueError:checks+=1
            else:raise AssertionError("invalid p accepted")
    receipt={"scope":"SYNTHETIC_UPSTREAM_EVALUATOR_FIXTURE_PARITY","source_blob":BLOB,"runner_sha256":sha(Path(__file__).read_bytes()),"checks":checks,"pass":True,"report":report,"actual_keys_accessed":0,"new_model_calls":0}
    with out.open("x") as f:json.dump(receipt,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(receipt,indent=2));print("RECEIPT_SHA256="+sha(out.read_bytes()))
if __name__=="__main__":main()
