"""GAPLOOM local evidence workspace. Run: python app.py"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path
import sqlite3, json, uuid, time, hashlib, mimetypes, re, io, os
from intelligence import analyze_file, pdf_bytes
from speech import transcribe, available as speech_available

ROOT = Path(__file__).parent
DB = ROOT / 'gaploom.db'
FILES = ROOT / 'evidence'
FILES.mkdir(exist_ok=True)
PACK = {'name':'Fictional pump station inspection (demo)', 'fictional':True, 'requirements':[
    {'id':'asset','label':'Asset identifier','weight':2,'hint':'Capture the equipment nameplate or enter a sourced observation.','action_id':'panel_photo','action_label':'Capture a clear panel photograph showing the identifier and gauge','effort':1.4},
    {'id':'pressure','label':'Pressure reading (bar)','weight':3,'hint':'Capture a readable gauge photograph and record the value.','min':0,'max':16,'action_id':'panel_photo','action_label':'Capture a clear panel photograph showing the identifier and gauge','effort':1.4},
    {'id':'leak','label':'Leak observation','weight':3,'hint':'Record a visual inspection with a clear photograph.'},
    {'id':'permit','label':'Work permit reference','weight':2,'hint':'Upload the permit document or record its reference.'}]}

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute('pragma foreign_keys=on')
    c.executescript('''create table if not exists tasks(id text primary key, name text, state text, created real);
    create table if not exists evidence(id text primary key,task_id text,kind text,filename text,sha256 text,created real,status text,note text, foreign key(task_id) references tasks(id));
    create table if not exists observations(id text primary key,task_id text,requirement text,value text,evidence_id text,confirmed integer,created real,foreign key(task_id) references tasks(id));
    create table if not exists audit(id integer primary key,task_id text,event text,detail text,created real);
    create table if not exists reviews(id text primary key,task_id text,note text,created real);
    create table if not exists packs(id text primary key,body text);''')
    c.execute('create table if not exists processing(evidence_id text primary key,result text,created real)')
    c.execute('create table if not exists acquisition(id text primary key,task_id text,action_id text,requirements text,before_debt integer,after_debt integer,evidence_id text,created real)')
    c.execute('insert or ignore into packs values (?,?)',('demo',json.dumps(PACK)))
    if 'pack_id' not in [x['name'] for x in c.execute('pragma table_info(tasks)')]: c.execute("alter table tasks add column pack_id text default 'demo'")
    if 'active' not in [x['name'] for x in c.execute('pragma table_info(observations)')]: c.execute('alter table observations add column active integer default 1')
    if 'supersedes' not in [x['name'] for x in c.execute('pragma table_info(observations)')]: c.execute('alter table observations add column supersedes text')
    c.commit();return c

def rows(c,sql,args=()): return [dict(x) for x in c.execute(sql,args)]
def pack_for(c,tid):
    row=c.execute('select pack_id from tasks where id=?',(tid,)).fetchone()
    if not row: raise ValueError('Task not found')
    record=c.execute('select body from packs where id=?',(row['pack_id'] or 'demo',)).fetchone()
    return json.loads(record['body'])
def validate_pack(pack):
    if not isinstance(pack,dict) or not isinstance(pack.get('name'),str) or not isinstance(pack.get('requirements'),list): raise ValueError('Invalid task pack')
    reqs=pack['requirements']
    if not 1<=len(reqs)<=50: raise ValueError('Pack requires 1–50 requirements')
    ids=set()
    for r in reqs:
        if not isinstance(r,dict) or not re.fullmatch('[a-z][a-z0-9_]{0,31}',str(r.get('id',''))) or not isinstance(r.get('label'),str) or not 1<=len(r['label'])<=100 or type(r.get('weight')) not in (int,float) or not 0<r['weight']<=10: raise ValueError('Invalid requirement')
        if r['id'] in ids: raise ValueError('Duplicate requirement ID')
        if 'action_id' in r and not re.fullmatch('[a-z][a-z0-9_]{0,31}',str(r['action_id'])):raise ValueError('Invalid action ID')
        if 'effort' in r and (type(r['effort']) not in (int,float) or not 0.1<=r['effort']<=10):raise ValueError('Invalid effort')
        for bound in ('min','max'):
            if bound in r and (type(r[bound]) not in (int,float) or not -1e6<=r[bound]<=1e6):raise ValueError('Invalid numeric rule')
        if 'min' in r and 'max' in r and r['min']>r['max']:raise ValueError('Invalid numeric range')
        ids.add(r['id']);r.setdefault('hint','Collect evidence for this requirement.')
    return pack
def log(c,tid,event,detail=''): c.execute('insert into audit(task_id,event,detail,created) values(?,?,?,?)',(tid,event,detail,time.time()))
def snapshot(c,tid):
    task=c.execute('select * from tasks where id=?',(tid,)).fetchone()
    if not task: raise ValueError('Task not found')
    ev=rows(c,'select * from evidence where task_id=? order by created desc',(tid,))
    for e in ev:
        p=c.execute('select result from processing where evidence_id=?',(e['id'],)).fetchone()
        e['processing']=json.loads(p['result']) if p else None
    obs=rows(c,'select * from observations where task_id=? order by created desc',(tid,))
    reqs=pack_for(c,tid)['requirements']; total=sum(r['weight'] for r in reqs); fulfilled=[]; gaps=[]; contradictions=[];validation=[]
    for r in reqs:
        vals=[o for o in obs if o['active'] and o['requirement']==r['id'] and o['confirmed'] and o['evidence_id'] and any(e['id']==o['evidence_id'] and e['status']=='usable' for e in ev)]
        unique={o['value'].strip().lower() for o in vals}
        for o in vals:
            if 'min' in r or 'max' in r:
                try:value=float(o['value'])
                except ValueError:validation.append({'observation':o['id'],'requirement':r['id'],'result':'invalid_number'})
                else:
                    if value<r.get('min',-float('inf')) or value>r.get('max',float('inf')):validation.append({'observation':o['id'],'requirement':r['id'],'result':'outside_configured_range'})
        if len(unique)>1: contradictions.append({'requirement':r['id'],'values':sorted(unique)})
        if vals and len(unique)==1 and not any(v['requirement']==r['id'] for v in validation): fulfilled.append(r['id'])
        else: gaps.append({'requirement':r['id'],'label':r['label'],'weight':r['weight'],'reason':'Rule validation failed' if any(v['requirement']==r['id'] for v in validation) else 'Contradictory observations' if len(unique)>1 else r['hint']})
    covered=sum(r['weight'] for r in reqs if r['id'] in fulfilled)
    groups={}
    for g in gaps:
        r=next(r for r in reqs if r['id']==g['requirement']);aid=r.get('action_id',r['id'])
        item=groups.setdefault(aid,{'action_id':aid,'requirement':g['requirement'],'requirements':[],'action':r.get('action_label',g['reason']),'weight':0,'effort':r.get('effort',1),'conflicts':0})
        item['requirements'].append(g['requirement']);item['weight']+=g['weight'];item['conflicts']+=int(g['reason']=='Contradictory observations')
    recommendations=[]
    for item in groups.values():
        item['estimated_benefit']=round(item['weight']/total,3)
        item['priority']=round(item['weight']/(item['effort']*(1+0.5*item['conflicts'])),3)
        item['why']='May address '+', '.join(item['requirements'])+'; weighted unresolved coverage divided by estimated effort. Benefit is an estimate.'
        recommendations.append(item)
    recommendations.sort(key=lambda x:-x['priority'])
    graph={'nodes':[{'id':tid,'type':'task','label':task['name']}]+[{'id':r['id'],'type':'requirement','label':r['label']} for r in reqs]+[{'id':e['id'],'type':'evidence','label':e['filename'] or e['kind']} for e in ev]+[{'id':o['id'],'type':'observation','label':o['value']} for o in obs]+[{'id':'conflict_'+x['requirement'],'type':'contradiction','label':'Conflict: '+x['requirement']} for x in contradictions]+[{'id':'rule_'+r['id'],'type':'rule','label':f"{r.get('min','-inf')} to {r.get('max','inf')}"} for r in reqs if 'min' in r or 'max' in r], 'edges':[{'from':tid,'to':r['id'],'type':'REQUIRES'} for r in reqs]+[{'from':o['id'],'to':o['requirement'],'type':'SUPPORTS'} for o in obs]+[{'from':o['id'],'to':o['evidence_id'],'type':'EXTRACTED_FROM'} for o in obs if o['evidence_id']]+[{'from':o['id'],'to':o['supersedes'],'type':'SUPERSEDES'} for o in obs if o['supersedes']]+[{'from':'conflict_'+x['requirement'],'to':x['requirement'],'type':'CONTRADICTS'} for x in contradictions]+[{'from':'rule_'+r['id'],'to':r['id'],'type':'REQUIRES'} for r in reqs if 'min' in r or 'max' in r]}
    return {'task':dict(task),'evidence':ev,'observations':obs,'requirements':reqs,'gaps':gaps,'contradictions':contradictions,'validation':validation,'coverage':round(100*covered/total),'debt':round(100*(total-covered)/total),'recommendations':recommendations,'acquisition':rows(c,'select * from acquisition where task_id=? order by created desc',(tid,)),'graph':graph,'reviews':rows(c,'select * from reviews where task_id=?',(tid,)),'audit':rows(c,'select * from audit where task_id=? order by created',(tid,)),'limitations':['Speech recognition depends on browser support','Automated extraction does not verify observations']}

def update_acquisition(c,tid,eid):
    debt=snapshot(c,tid)['debt']
    c.execute('update acquisition set after_debt=? where task_id=? and evidence_id=?',(debt,tid,eid))

def sync_state(c,tid):
    s=snapshot(c,tid);old=s['task']['state']
    if old=='DOSSIER_GENERATED':return old
    for conflict in s['contradictions']:
        note='Automatic escalation: contradictory confirmed values for '+conflict['requirement']
        if not c.execute('select 1 from reviews where task_id=? and note=?',(tid,note)).fetchone():
            c.execute('insert into reviews values(?,?,?,?)',(uuid.uuid4().hex[:12],tid,note,time.time()));log(c,tid,'AUTO_ESCALATED',note)
    for observation in s['observations']:
        if observation['active'] and re.search(r'\b(certified|certify|safe to operate|approved for use)\b',observation['value'],re.I):
            note='Automatic escalation: professional conclusion requested in observation '+observation['id']
            if not c.execute('select 1 from reviews where task_id=? and note=?',(tid,note)).fetchone():
                c.execute('insert into reviews values(?,?,?,?)',(uuid.uuid4().hex[:12],tid,note,time.time()));log(c,tid,'AUTO_ESCALATED',note)
    s=snapshot(c,tid)
    if s['reviews']:new='REVIEW_REQUIRED'
    elif s['contradictions']:new='CLARIFICATION_REQUIRED'
    elif s['gaps']:new='AWAITING_EVIDENCE'
    else:new='REVIEW_REQUIRED'
    if new!=old:
        c.execute('update tasks set state=? where id=?',(new,tid));log(c,tid,'STATE_CHANGED',old+' -> '+new)
    return new

class Handler(BaseHTTPRequestHandler):
    def send(self,obj,status=200,ctype='application/json'):
        body=obj if isinstance(obj,bytes) else (obj if ctype=='text/html' else json.dumps(obj)).encode()
        self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob:");self.end_headers();self.wfile.write(body)
    def payload(self):
        n=int(self.headers.get('Content-Length','0'))
        if n>8_000_000: raise ValueError('Upload exceeds 8 MB')
        return self.rfile.read(n)
    def route(self):
        path=urlparse(self.path).path; c=connect()
        try:
            if self.command=='GET' and path=='/': return self.send((ROOT/'index.html').read_text(encoding='utf-8'),'200' if False else 200,'text/html')
            if self.command=='GET' and path=='/enhancements.js': return self.send((ROOT/'enhancements.js').read_bytes(),ctype='application/javascript')
            if self.command=='GET' and path=='/graph.js': return self.send((ROOT/'graph.js').read_bytes(),ctype='application/javascript')
            if self.command=='GET' and path=='/api/health': return self.send({'ok':True})
            if self.command=='GET' and path=='/api/capabilities':
                from intelligence import tesseract_binary
                try:import pypdf;pdf=True
                except ImportError:pdf=False
                try:import PIL;blur=True
                except ImportError:blur=False
                return self.send({'ocr':bool(tesseract_binary()),'speech_local':speech_available(),'pdf_text':pdf,'blur':blur})
            if self.command=='GET' and path=='/api/evaluation':
                import evaluation
                return self.send(evaluation.run())
            if self.command=='GET' and path=='/api/media-results':
                report=ROOT/'outputs'/'media-results.json'
                return self.send(json.loads(report.read_text(encoding='utf-8')) if report.exists() else {'status':'not_measured'})
            if self.command=='GET' and path=='/api/tasks': return self.send(rows(c,'select * from tasks order by created desc'))
            if self.command=='GET' and path=='/api/pack': return self.send(PACK)
            if self.command=='GET' and path=='/api/packs': return self.send([{'id':r['id'],'name':json.loads(r['body'])['name']} for r in c.execute('select * from packs')])
            if self.command=='POST' and path=='/api/packs':
                pack=validate_pack(json.loads(self.payload()));pid=uuid.uuid4().hex[:12]
                c.execute('insert into packs values(?,?)',(pid,json.dumps(pack)));c.commit();return self.send({'id':pid,'pack':pack},201)
            if self.command=='POST' and path=='/api/tasks':
                data=json.loads(self.payload());tid=uuid.uuid4().hex[:12];name=str(data.get('name') or 'Pump station inspection')[:100];pid=data.get('pack_id','demo')
                if not c.execute('select 1 from packs where id=?',(pid,)).fetchone(): raise ValueError('Task pack not found')
                c.execute('insert into tasks(id,name,state,created,pack_id) values(?,?,?,?,?)',(tid,name,'IN_PROGRESS',time.time(),pid));log(c,tid,'TASK_CREATED');c.commit();return self.send(snapshot(c,tid),201)
            m=re.fullmatch(r'/api/tasks/([a-f0-9]{12})(?:/(.*))?',path)
            if m:
                tid,sub=m.groups(); sub=sub or ''
                if self.command=='GET' and sub=='': return self.send(snapshot(c,tid))
                if self.command=='POST' and sub=='reopen':
                    c.execute('update tasks set state=? where id=?',('IN_PROGRESS',tid));log(c,tid,'TASK_REOPENED');c.commit();return self.send(snapshot(c,tid))
                if self.command=='GET' and sub=='dossier':
                    c.execute('update tasks set state=? where id=?',('DOSSIER_GENERATED',tid));log(c,tid,'DOSSIER_GENERATED','JSON');c.commit();return self.send(snapshot(c,tid))
                if self.command=='GET' and sub=='dossier.pdf':
                    c.execute('update tasks set state=? where id=?',('DOSSIER_GENERATED',tid));log(c,tid,'DOSSIER_GENERATED','PDF');c.commit()
                    s=snapshot(c,tid);lines=['GAPLOOM - EVIDENCE DOSSIER','Fictional task / review preparation only',f"Task: {s['task']['name']}  ID: {tid}",f"State: {s['task']['state']}",f"Coverage: {s['coverage']}%  Evidence debt: {s['debt']}%",'REQUIREMENTS']
                    lines += [f"{r['id']}: {r['label']} - {'OPEN' if any(g['requirement']==r['id'] for g in s['gaps']) else 'COVERED'}" for r in s['requirements']]
                    lines += ['OBSERVATIONS']+[f"{o['requirement']}: {o['value']}  Source: {o['evidence_id'] or 'UNSUPPORTED'}  Confirmed: {bool(o['confirmed'])}" for o in s['observations']]
                    lines += ['EVIDENCE']+[f"{e['id']} {e['filename']} SHA256:{e['sha256']} Status:{e['status']}" for e in s['evidence']]
                    lines += ['CONTRADICTIONS']+[f"{x['requirement']}: {', '.join(x['values'])}" for x in s['contradictions']]
                    lines += ['VALIDATION']+[f"{x['requirement']} observation {x['observation']}: {x['result']}" for x in s['validation']]
                    lines += ['REVIEW NOTES']+[x['note'] for x in s['reviews']]
                    lines += ['RECOMMENDED ACTIONS']+[x['action'] for x in s['recommendations']]
                    lines += ['AUDIT']+[f"{x['event']} {x['detail']}" for x in s['audit']]
                    lines += ['LIMITATIONS']+s['limitations']
                    return self.send(pdf_bytes(lines),ctype='application/pdf')
                if self.command=='POST' and sub=='evidence':
                    before=snapshot(c,tid);raw=self.payload();kind=self.headers.get('X-Evidence-Kind','file')[:30];name=Path(self.headers.get('X-Filename','upload')).name[:100]
                    if not name.lower().endswith(('.png','.jpg','.jpeg','.pdf','.webp','.wav','.mp3','.webm','.txt')): raise ValueError('Unsupported file type')
                    if not raw: raise ValueError('Empty evidence')
                    digest=hashlib.sha256(raw).hexdigest();dup=c.execute('select id from evidence where task_id=? and sha256=?',(tid,digest)).fetchone()
                    if dup: return self.send({'duplicate':dup['id']},409)
                    eid=uuid.uuid4().hex[:12];(FILES/eid).write_bytes(raw)
                    c.execute('insert into evidence values(?,?,?,?,?,?,?,?)',(eid,tid,kind,name,digest,time.time(),'unverified',''))
                    result=analyze_file(raw,name)
                    c.execute('insert into processing values(?,?,?)',(eid,json.dumps(result),time.time()))
                    if before['recommendations']:
                        rec=before['recommendations'][0]
                        c.execute('insert into acquisition values(?,?,?,?,?,?,?,?)',(uuid.uuid4().hex[:12],tid,rec['action_id'],json.dumps(rec['requirements']),before['debt'],None,eid,time.time()))
                    log(c,tid,'EVIDENCE_ADDED',eid);sync_state(c,tid);c.commit();return self.send(snapshot(c,tid),201)
                if self.command=='POST' and sub=='observations':
                    d=json.loads(self.payload());req=d.get('requirement');eid=d.get('evidence_id');value=str(d.get('value','')).strip()[:500]
                    if req not in [r['id'] for r in pack_for(c,tid)['requirements']] or not value: raise ValueError('Invalid observation')
                    if eid and not c.execute('select 1 from evidence where id=? and task_id=?',(eid,tid)).fetchone(): raise ValueError('Invalid evidence reference')
                    oid=uuid.uuid4().hex[:12];c.execute('insert into observations(id,task_id,requirement,value,evidence_id,confirmed,created) values(?,?,?,?,?,?,?)',(oid,tid,req,value,eid,1 if d.get('confirmed') else 0,time.time()))
                    log(c,tid,'OBSERVATION_ADDED',oid);sync_state(c,tid);update_acquisition(c,tid,eid);c.commit();return self.send(snapshot(c,tid),201)
                correction=re.fullmatch(r'observations/([a-f0-9]{12})/supersede',sub)
                if self.command=='POST' and correction:
                    oldid=correction.group(1);old=c.execute('select * from observations where id=? and task_id=? and active=1',(oldid,tid)).fetchone()
                    if not old:raise ValueError('Active observation not found')
                    d=json.loads(self.payload());eid=d.get('evidence_id');value=str(d.get('value','')).strip()[:500]
                    if not value or not eid or not c.execute('select 1 from evidence where id=? and task_id=?',(eid,tid)).fetchone():raise ValueError('Correction needs a value and task evidence')
                    new=uuid.uuid4().hex[:12];c.execute('update observations set active=0 where id=?',(oldid,))
                    c.execute('insert into observations(id,task_id,requirement,value,evidence_id,confirmed,created,active,supersedes) values(?,?,?,?,?,?,?,?,?)',(new,tid,old['requirement'],value,eid,1 if d.get('confirmed') else 0,time.time(),1,oldid))
                    log(c,tid,'OBSERVATION_SUPERSEDED',oldid+' -> '+new);sync_state(c,tid);update_acquisition(c,tid,eid);c.commit();return self.send(snapshot(c,tid),201)
                if self.command=='POST' and sub=='review':
                    d=json.loads(self.payload());note=str(d.get('note','')).strip()[:1000]
                    if not note: raise ValueError('Review note required')
                    c.execute('insert into reviews values(?,?,?,?)',(uuid.uuid4().hex[:12],tid,note,time.time()));c.execute('update tasks set state=? where id=?',('REVIEW_REQUIRED',tid));log(c,tid,'ESCALATED',note);c.commit();return self.send(snapshot(c,tid))
                e=re.fullmatch(r'evidence/([a-f0-9]{12})(?:/(status|transcribe))?',sub)
                if e:
                    eid,action=e.groups();record=c.execute('select * from evidence where id=? and task_id=?',(eid,tid)).fetchone()
                    if not record: raise ValueError('Evidence not found')
                    if self.command=='GET' and not action:
                        return self.send((FILES/eid).read_bytes(),ctype=mimetypes.guess_type(record['filename'])[0] or 'application/octet-stream')
                    if self.command=='POST' and action=='transcribe':
                        if not record['filename'].lower().endswith(('.wav','.mp3','.webm')):raise ValueError('Audio file required')
                        result=transcribe(FILES/eid)
                        previous=c.execute('select result from processing where evidence_id=?',(eid,)).fetchone()
                        data=json.loads(previous['result']) if previous else {}
                        data['speech']=result
                        c.execute('insert or replace into processing values(?,?,?)',(eid,json.dumps(data),time.time()));log(c,tid,'TRANSCRIBED',eid+':'+result['status']);c.commit();return self.send(snapshot(c,tid))
                    if self.command=='POST' and action:
                        d=json.loads(self.payload());status=d.get('status')
                        if status not in ('usable','unreadable','unverified'): raise ValueError('Invalid status')
                        c.execute('update evidence set status=?,note=? where id=?',(status,str(d.get('note',''))[:300],eid));log(c,tid,'EVIDENCE_STATUS',eid+':'+status);sync_state(c,tid);update_acquisition(c,tid,eid);c.commit();return self.send(snapshot(c,tid))
            return self.send({'error':'Not found'},404)
        finally:c.close()
    def do_GET(self):
        try:self.route()
        except (ValueError,json.JSONDecodeError) as e:self.send({'error':str(e)},400)
    def do_POST(self):
        try:self.route()
        except (ValueError,json.JSONDecodeError) as e:self.send({'error':str(e)},400)

if __name__=='__main__':
    host=os.environ.get('GAPLOOM_HOST','127.0.0.1');port=int(os.environ.get('PORT',os.environ.get('GAPLOOM_PORT','8765')))
    connect().close();print(f'GAPLOOM running at http://{host}:{port}',flush=True);ThreadingHTTPServer((host,port),Handler).serve_forever()
