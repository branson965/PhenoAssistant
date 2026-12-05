"""Development audit: finite cohort, binary partial labels, exact bounds."""
import argparse,csv,hashlib,itertools,json
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

STATES=('0','1','?')
CELLS={'correct_acceptance':(1,1),'false_acceptance':(1,0),'false_penalty':(0,1),'correct_rejection':(0,0)}
def require(c,m):
    if not c: raise ValueError(m)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def choices(x):
    require(x in STATES,'invalid label');return (0,1) if x=='?' else (int(x),)
def bounds(options,weights):
    return (sum(w*min(x) for w,x in zip(weights,options)),sum(w*max(x) for w,x in zip(weights,options)))
def record(b): return {'lower':float(b[0]),'upper':float(b[1]),'exact':[str(x) for x in b]}
def event_bounds(rows,weights,event):
    return bounds([tuple(int((s,v)==event) for s,v in itertools.product(choices(r['S']),choices(r['V']))) for r in rows],weights)
def contrast(a,b,weights,k):
    return bounds([tuple(x-y for x,y in itertools.product(choices(r[k]),choices(t[k]))) for r,t in zip(a,b)],weights)
def reversal(s,v):
    certain=(s[0]>0 and v[1]<0) or (s[1]<0 and v[0]>0)
    possible=(s[1]>0 and v[0]<0) or (s[0]<0 and v[1]>0)
    return 'CERTAIN' if certain else 'POSSIBLE_NOT_CERTAIN' if possible else 'IMPOSSIBLE'
def analyse(tasks,models,rows):
    require(bool(tasks) and len(models)>=2 and len(set(models))==len(models),'invalid cohort/models')
    ids=[r['task_id'] for r in tasks];groups=[r['dataset_id'] for r in tasks]
    require(len(set(ids))==len(ids) and all(ids) and all(groups),'bad task identity')
    expected={(t,m) for t in ids for m in models}; lookup={}
    for r in rows:
        key=(r['task_id'],r['model']);require(key in expected and key not in lookup,'unexpected or duplicate slot')
        require(r['S'] in STATES and r['V'] in STATES and r['evidence_id'].strip(),'invalid labels/evidence');lookup[key]=r
    require(set(lookup)==expected,'missing slot')
    counts=Counter(groups);report={}
    for mode,w in [('task',[F(1,len(ids)) for t in ids]),('dataset_balanced',[F(1,len(counts)*counts[g]) for g in groups])]:
        per={m:[lookup[t,m] for t in ids] for m in models};flat=[r for m in models for r in per[m]];fw=[x/len(models) for m in models for x in w]
        cells={k:record(event_bounds(flat,fw,e)) for k,e in CELLS.items()}
        summaries={m:{'fully_resolved':sum(r['S']!='?' and r['V']!='?' for r in per[m]),'cells':{k:record(event_bounds(per[m],w,e)) for k,e in CELLS.items()},'S':record(bounds([choices(r['S']) for r in per[m]],w)),'V':record(bounds([choices(r['V']) for r in per[m]],w))} for m in models}
        pairs=[]
        for a,b in itertools.combinations(models,2):
            s=contrast(per[a],per[b],w,'S');v=contrast(per[a],per[b],w,'V')
            pairs.append({'a':a,'b':b,'S_difference':record(s),'V_difference':record(v),'reversal':reversal(s,v)})
        report[mode]={'cells':cells,'models':summaries,'pairs':pairs}
    return {'tasks':len(ids),'dataset_ids':len(counts),'slots':len(rows),'fully_resolved':sum(r['S']!='?' and r['V']!='?' for r in rows),'analysis':report,'scope':'FINITE_COHORT_RECTANGULAR_COMPLETIONS_NOT_CONFIDENCE_INTERVALS'}
def selftest():
    patterns=list(itertools.product(STATES,repeat=2));checked=0
    for p in patterns:
        r={'S':p[0],'V':p[1]}
        for e in CELLS.values():
            outcomes=[int(x==e) for x in itertools.product(choices(p[0]),choices(p[1]))]
            assert event_bounds([r],[F(1)],e)==(min(outcomes),max(outcomes));checked+=1
    w=[F(1,2)]*2
    for pat in itertools.product(patterns,repeat=4):
        a=[dict(zip(('S','V'),x)) for x in pat[:2]];b=[dict(zip(('S','V'),x)) for x in pat[2:]]
        s=contrast(a,b,w,'S');v=contrast(a,b,w,'V');seen=[];sd=[];vd=[]
        for z in itertools.product(*(list(itertools.product(choices(x[0]),choices(x[1]))) for x in pat)):
            ds=F(z[0][0]+z[1][0]-z[2][0]-z[3][0],2);dv=F(z[0][1]+z[1][1]-z[2][1]-z[3][1],2)
            sd.append(ds);vd.append(dv);seen.append(ds*dv<0)
        assert s==(min(sd),max(sd)) and v==(min(vd),max(vd))
        assert reversal(s,v)==('CERTAIN' if all(seen) else 'POSSIBLE_NOT_CERTAIN' if any(seen) else 'IMPOSSIBLE');checked+=1
    tasks=[{'task_id':'t','dataset_id':'g'}];models=['a','b'];rows=[{'task_id':'t','model':m,'S':'1','V':'0','evidence_id':'fixture'} for m in models]
    for bad in (rows[:1],rows+[rows[0]],rows+[dict(rows[0],model='c')], [dict(rows[0],S='x'),rows[1]],[dict(rows[0],evidence_id=''),rows[1]]):
        try:analyse(tasks,models,bad)
        except ValueError:checked+=1
        else:raise AssertionError('bad input accepted')
    # Three tasks, unequal group size: group-weighted difference is distinct.
    tasks=[{'task_id':str(i),'dataset_id':'g1' if i<2 else 'g2'} for i in range(3)]
    rows=[{'task_id':str(i),'model':m,'S':str(int((i<2)==(m=='a'))),'V':str(int((i<2)!=(m=='a'))),'evidence_id':'fixture'} for i in range(3) for m in models]
    r=analyse(tasks,models,rows);assert r['analysis']['task']['pairs'][0]['reversal']=='CERTAIN';assert r['analysis']['dataset_balanced']['pairs'][0]['reversal']=='IMPOSSIBLE';checked+=2
    return {'checks':checked,'all_pass':True,'external_outcomes_accessed':0,'model_calls':0}
def read(p,fields):
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);require(r.fieldnames==fields,'unexpected CSV schema');return list(r)
def main():
    p=argparse.ArgumentParser();p.add_argument('--selftest',action='store_true');p.add_argument('--cohort',type=Path);p.add_argument('--cohort-sha');p.add_argument('--labels',type=Path);p.add_argument('--labels-sha');p.add_argument('--models',nargs='+');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    require(not a.out.exists(),'preserve existing receipt')
    if a.selftest:r=selftest()
    else:
        require(a.cohort and a.labels and a.models and a.cohort_sha and a.labels_sha,'locked cohort and label hashes required')
        require(sha(a.cohort)==a.cohort_sha and sha(a.labels)==a.labels_sha,'input hash mismatch')
        r=analyse(read(a.cohort,['task_id','dataset_id']),a.models,read(a.labels,['task_id','model','S','V','evidence_id']));r.update(cohort_sha256=a.cohort_sha,labels_sha256=a.labels_sha)
    r['runner_sha256']=sha(Path(__file__));a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(r,indent=2));print('RECEIPT_SHA256='+sha(a.out))
if __name__=='__main__':main()
