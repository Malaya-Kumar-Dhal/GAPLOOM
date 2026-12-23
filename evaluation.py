"""Reproducible, independently specified deterministic evaluation fixtures."""
import tempfile, pathlib, json, time
import app

CASES=[
    {'name':'empty','observations':[],'expected_debt':100,'expected_conflict':False,'expected_next':'asset'},
    {'name':'one covered','observations':[('asset','PX-17')],'expected_debt':80,'expected_conflict':False,'expected_next':'leak'},
    {'name':'contradictory pressure','observations':[('pressure','4.0'),('pressure','5.0')],'expected_debt':100,'expected_conflict':True,'expected_next':'leak'},
    {'name':'complete','observations':[('asset','PX-17'),('pressure','4.0'),('leak','none visible'),('permit','WP-22')],'expected_debt':0,'expected_conflict':False,'expected_next':None},
]

def run():
    old=app.DB
    results=[]
    with tempfile.TemporaryDirectory() as d:
        app.DB=pathlib.Path(d)/'eval.db'
        try:
            c=app.connect()
            try:
                for case in CASES:
                    tid=case['name'];now=time.time()
                    c.execute('insert into tasks(id,name,state,created,pack_id) values(?,?,?,?,?)',(tid,tid,'IN_PROGRESS',now,'demo'))
                    c.execute('insert into evidence values(?,?,?,?,?,?,?,?)',(tid,tid,'file','fixture.txt','fixture',now,'usable','Independent synthetic fixture'))
                    for i,(req,value) in enumerate(case['observations']):
                        c.execute('insert into observations(id,task_id,requirement,value,evidence_id,confirmed,created) values(?,?,?,?,?,?,?)',(tid+str(i),tid,req,value,tid,1,now+i))
                    start=time.perf_counter();s=app.snapshot(c,tid);latency=(time.perf_counter()-start)*1000
                    next_id=s['recommendations'][0]['requirement'] if s['recommendations'] else None
                    sequential=s['gaps'][0]['requirement'] if s['gaps'] else None
                    passed=s['debt']==case['expected_debt'] and bool(s['contradictions'])==case['expected_conflict'] and next_id==case['expected_next']
                    results.append({'case':case['name'],'passed':passed,'debt':s['debt'],'expected_debt':case['expected_debt'],'contradiction':bool(s['contradictions']),'expected_contradiction':case['expected_conflict'],'active_next':next_id,'expected_next':case['expected_next'],'sequential_next':sequential,'snapshot_latency_ms':round(latency,3)})
            finally:c.close()
        finally:app.DB=old
    return {'dataset':'Synthetic deterministic fixtures; no speech or vision accuracy measured','cases':results,'passed':sum(x['passed'] for x in results),'total':len(results)}

if __name__=='__main__':print(json.dumps(run(),indent=2))
