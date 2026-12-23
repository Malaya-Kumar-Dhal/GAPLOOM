import unittest, tempfile, pathlib, sqlite3, time
import app
import intelligence
import speech

class CoreTest(unittest.TestCase):
    def test_api_flow_without_socket(self):
        import io, json
        class Local(app.Handler):
            def __init__(self,method,path,body=b'',headers=None):
                self.command=method;self.path=path;self.rfile=io.BytesIO(body);self.headers={'Content-Length':str(len(body)),**(headers or {})};self.response=None
            def send(self,obj,status=200,ctype='application/json'):
                self.response=(status,obj,ctype)
        old_db,old_files=app.DB,app.FILES
        with tempfile.TemporaryDirectory() as directory:
            app.DB=pathlib.Path(directory)/'test.db';app.FILES=pathlib.Path(directory)/'evidence';app.FILES.mkdir()
            try:
                app.connect().close()
                h=Local('POST','/api/tasks',b'{}');h.route();self.assertEqual(h.response[0],201);tid=h.response[1]['task']['id']
                h=Local('POST',f'/api/tasks/{tid}/evidence',b'asset PX-17',{'X-Filename':'asset.txt'});h.route();self.assertEqual(h.response[0],201);eid=h.response[1]['evidence'][0]['id']
                duplicate=Local('POST',f'/api/tasks/{tid}/evidence',b'asset PX-17',{'X-Filename':'asset.txt'});duplicate.route();self.assertEqual(duplicate.response[0],409)
                h=Local('POST',f'/api/tasks/{tid}/evidence/{eid}/status',json.dumps({'status':'usable'}).encode());h.route()
                h=Local('POST',f'/api/tasks/{tid}/observations',json.dumps({'requirement':'asset','value':'PX-17','evidence_id':eid,'confirmed':True}).encode());h.route();self.assertEqual(h.response[1]['debt'],80)
                self.assertEqual(h.response[1]['acquisition'][0]['before_debt'],100)
                self.assertEqual(h.response[1]['acquisition'][0]['after_debt'],80)
                oid=h.response[1]['observations'][0]['id']
                h=Local('POST',f'/api/tasks/{tid}/observations/{oid}/supersede',json.dumps({'value':'PX-18','evidence_id':eid,'confirmed':True}).encode());h.route();self.assertEqual(h.response[1]['debt'],80);self.assertEqual(h.response[1]['observations'][1]['active'],0)
                h=Local('GET',f'/api/tasks/{tid}/dossier.pdf');h.route();self.assertTrue(h.response[1].startswith(b'%PDF'))
                audio=(pathlib.Path(__file__).parent/'demo_assets'/'synthetic_english_speech.wav').read_bytes()
                h=Local('POST',f'/api/tasks/{tid}/evidence',audio,{'X-Filename':'voice.wav'});h.route();audio_id=h.response[1]['evidence'][0]['id']
                h=Local('POST',f'/api/tasks/{tid}/evidence/{audio_id}/transcribe');h.route();self.assertEqual(h.response[1]['evidence'][0]['processing']['speech']['status'],'transcribed')
                h=Local('GET',f'/api/tasks/{tid}');h.route();self.assertEqual(h.response[1]['task']['state'],'DOSSIER_GENERATED')
                h=Local('POST',f'/api/tasks/{tid}/reopen');h.route();self.assertEqual(h.response[1]['task']['state'],'IN_PROGRESS')
            finally:app.DB,app.FILES=old_db,old_files
    def test_pdf_export(self):
        data=intelligence.pdf_bytes(['GAPLOOM','Evidence dossier'])
        self.assertTrue(data.startswith(b'%PDF-1.4'))
        self.assertIn(b'%%EOF',data)
        self.assertIn(b'GAPLOOM',data)
    def test_processing_fallback(self):
        result=intelligence.analyze_file(b'hello','note.txt')
        self.assertEqual(result['text']['text'],'hello')
        self.assertIn(intelligence.analyze_file(b'not an image','bad.png')['quality']['status'],('unavailable','unreadable'))
    def test_demo_assets_are_labeled(self):
        root=pathlib.Path(__file__).parent/'demo_assets'
        self.assertTrue((root/'fictional_readable_gauge.png').read_bytes().startswith(b'\x89PNG'))
        self.assertTrue((root/'fictional_blurred_gauge.png').read_bytes().startswith(b'\x89PNG'))
        self.assertIn('not speech',(root/'README.md').read_text(encoding='utf-8'))
    def test_live_media_providers(self):
        root=pathlib.Path(__file__).parent/'demo_assets'
        clear=intelligence.analyze_file((root/'fictional_readable_gauge.png').read_bytes(),'gauge.png')
        blurred=intelligence.analyze_file((root/'fictional_blurred_gauge.png').read_bytes(),'gauge.png')
        self.assertEqual(clear['quality']['status'],'readable')
        self.assertEqual(blurred['quality']['status'],'blurred')
        self.assertIn('PX-17',clear['text']['text'])
        self.assertNotIn('PX-17',blurred['text']['text'])
        self.assertIn('Asset PX-17',intelligence.extract_text(intelligence.pdf_bytes(['Asset PX-17']),'report.pdf')['text'])
        self.assertTrue(speech.available())
        self.assertEqual(speech.transcribe(root/'synthetic_noise_only.wav')['status'],'no_speech_detected')
    def test_pack_validation(self):
        import copy
        self.assertEqual(app.validate_pack(copy.deepcopy(app.PACK))['name'],app.PACK['name'])
        bad=copy.deepcopy(app.PACK);bad['requirements'][1]['id']='asset'
        with self.assertRaises(ValueError): app.validate_pack(bad)
        bad=copy.deepcopy(app.PACK);bad['requirements'][1]['min']=20
        with self.assertRaises(ValueError): app.validate_pack(bad)
    def test_debt_and_contradiction(self):
        c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row
        c.executescript('''create table tasks(id text,name text,state text,created real,pack_id text);create table packs(id text,body text);create table evidence(id text,task_id text,kind text,filename text,sha256 text,created real,status text,note text);create table observations(id text,task_id text,requirement text,value text,evidence_id text,confirmed integer,created real,active integer default 1,supersedes text);create table audit(id integer primary key,task_id text,event text,detail text,created real);create table reviews(id text,task_id text,note text,created real);create table processing(evidence_id text primary key,result text,created real);create table acquisition(id text primary key,task_id text,action_id text,requirements text,before_debt integer,after_debt integer,evidence_id text,created real);''')
        import json
        c.execute('insert into packs values(?,?)',('demo',json.dumps(app.PACK)))
        c.execute('insert into tasks values(?,?,?,?,?)',('task','Demo','IN_PROGRESS',time.time(),'demo'))
        self.assertEqual(app.snapshot(c,'task')['debt'],100)
        self.assertEqual(app.snapshot(c,'task')['recommendations'][0]['requirements'],['asset','pressure'])
        c.execute('insert into evidence values(?,?,?,?,?,?,?,?)',('e','task','file','gauge.jpg','x',time.time(),'usable',''))
        c.execute('insert into observations(id,task_id,requirement,value,evidence_id,confirmed,created) values(?,?,?,?,?,?,?)',('o','task','pressure','4.0','e',1,time.time()))
        self.assertEqual(app.snapshot(c,'task')['debt'],70)
        c.execute('insert into observations(id,task_id,requirement,value,evidence_id,confirmed,created) values(?,?,?,?,?,?,?)',('p','task','pressure','5.0','e',1,time.time()))
        s=app.snapshot(c,'task');self.assertEqual(s['debt'],100);self.assertEqual(len(s['contradictions']),1)
    def test_numeric_rule(self):
        import json
        c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row
        c.executescript('''create table tasks(id text,name text,state text,created real,pack_id text);create table packs(id text,body text);create table evidence(id text,task_id text,kind text,filename text,sha256 text,created real,status text,note text);create table observations(id text,task_id text,requirement text,value text,evidence_id text,confirmed integer,created real,active integer default 1,supersedes text);create table audit(id integer primary key,task_id text,event text,detail text,created real);create table reviews(id text,task_id text,note text,created real);create table processing(evidence_id text primary key,result text,created real);create table acquisition(id text primary key,task_id text,action_id text,requirements text,before_debt integer,after_debt integer,evidence_id text,created real);''')
        c.execute('insert into packs values(?,?)',('demo',json.dumps(app.PACK)))
        c.execute('insert into tasks values(?,?,?,?,?)',('task','Demo','IN_PROGRESS',time.time(),'demo'))
        c.execute('insert into evidence values(?,?,?,?,?,?,?,?)',('e','task','file','gauge.jpg','x',time.time(),'usable',''))
        c.execute('insert into observations(id,task_id,requirement,value,evidence_id,confirmed,created) values(?,?,?,?,?,?,?)',('o','task','pressure','99','e',1,time.time()))
        s=app.snapshot(c,'task');self.assertEqual(s['debt'],100);self.assertEqual(s['validation'][0]['result'],'outside_configured_range')
        c.execute('insert into observations(id,task_id,requirement,value,evidence_id,confirmed,created) values(?,?,?,?,?,?,?)',('p','task','leak','certified safe to operate','e',1,time.time()))
        self.assertEqual(app.sync_state(c,'task'),'REVIEW_REQUIRED')
        self.assertTrue(any('professional conclusion' in x['note'] for x in app.snapshot(c,'task')['reviews']))

if __name__=='__main__': unittest.main()
