import unittest,sys,json,hashlib,io
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from render_only import App,Bootstrap,configured,BASE_MANIFEST,startup_mark,serve
from test_owner_otp import OTPFixture
from test_cloud import U,E,B,UP,DB,H,SOURCE_PROJECT,C
from p34.auth import ManagedOwner,COOKIE
from p34.backend import Portfolio,Closed
O='https://p34-fixture.onrender.com'
class TestApp(unittest.TestCase):
 def fixtures(self):
  f=OTPFixture();f.auth=ManagedOwner(B,O,U,UP,E,f.call);db=DB();p=Portfolio(lambda:db,H,4,SOURCE_PROJECT);clock=[1000]
  return App(O,f.auth,p,lambda:clock[0]),f,db,clock
 def req(self,a,b=None,c=None,path='/api/portfolio',origin=O):
  h={'host':O[8:],'origin':origin,'sec-fetch-site':'same-origin','content-type':'application/json'}
  if c:h['cookie']=COOKIE+'='+c
  return a.request('GET' if b is None else 'POST',path,h,b'' if b is None else json.dumps(b).encode())
 def test_public_shell_only(self):
  a,f,d,_=self.fixtures()
  r=self.req(a,path='/');self.assertEqual(r[0],200);self.assertIn(b'Private owner sign-in',r[2]);self.assertNotIn(b'id="workspace"',r[2])
  for path in ('/login.js','/login.css'):self.assertEqual(self.req(a,path=path)[0],200)
  for path in ('/app.js','/style.css','/base/p34/backend.py','/owner-verification.html'):
   self.assertGreaterEqual(self.req(a,path=path)[0],400)
  self.assertEqual(self.req(a,{'action':'read','operation':'summary','args':{}})[0],401)
  self.assertFalse(d.calls);self.assertFalse(f.calls)
 def test_explicit_otp_and_only_then_dashboard_read_logout(self):
  a,f,d,_=self.fixtures();r=self.req(a,{'action':'signin-code-send','email':E});self.assertEqual(r[0],200);self.assertFalse(d.calls)
  self.assertEqual(self.req(a,{'action':'signin-code-confirm','email':E,'otp':'987654'})[0],200)
  r=self.req(a,c=C,path='/');self.assertIn(b'id="workspace"',r[2]);self.assertEqual(self.req(a,c=C,path='/app.js')[0],200)
  r=self.req(a,{'action':'read','operation':'summary','args':{}},C);self.assertEqual(json.loads(r[2])['messages'],2)
  self.assertEqual(self.req(a,{'action':'logout'},C)[0],200);self.assertEqual(self.req(a,c=C,path='/app.js')[0],401)
  self.assertEqual(self.req(a,{'action':'read','operation':'summary','args':{}},C)[0],401)
 def test_owner_same_body_page_after_login_and_revocation(self):
  a,f,d,_=self.fixtures();self.assertEqual(self.req(a,{'action':'signin-code-send','email':E})[0],200);self.assertEqual(self.req(a,{'action':'signin-code-confirm','email':E,'otp':'987654'})[0],200)
  d.body='अ😀'*17000;digest=hashlib.sha256(d.body.encode()).hexdigest();args={'conversation_id':'c','node_id':'n','body_offset':16000,'expected_body_sha256':digest};req={'action':'read','operation':'evidence','args':args}
  self.assertEqual(json.loads(self.req(a,req,C)[2])['body_text'],d.body[16000:32000]);self.assertEqual(self.req(a,req)[0],401)
  self.assertEqual(self.req(a,{**req,'args':{**args,'expected_body_sha256':'f'*64}},C)[0],503);self.assertEqual(self.req(a,{'action':'logout'},C)[0],200);self.assertEqual(self.req(a,req,C)[0],401)
 def test_generic_send_and_rate_and_no_signup_reset(self):
  a,f,d,clock=self.fixtures()
  r=self.req(a,{'action':'signin-code-send','email':'foreign@example.test'});self.assertEqual(r[0],200);self.assertFalse(f.calls)
  for _ in range(5):self.assertEqual(self.req(a,{'action':'signin-code-send','email':E})[0],200)
  self.assertEqual(len(f.calls),3)
  self.assertEqual(self.req(a,{'action':'signin-code-send','email':E},origin='https://evil.invalid')[0],403)
  for act in ('verification-send','password-reset-send','signup','login'):self.assertEqual(self.req(a,{'action':act,'email':E})[0],403)
  self.assertEqual(len(f.calls),3);self.assertFalse(d.calls)
 def test_unverified_or_wrong_owner_never_dashboard(self):
  for key,value in [('verified',False),('user','other'),('tamper',True)]:
   a,f,d,_=self.fixtures();setattr(f,key,value)
   self.req(a,{'action':'signin-code-send','email':E});self.assertEqual(self.req(a,{'action':'signin-code-confirm','email':E,'otp':'987654'})[0],401)
   self.assertEqual(self.req(a,c=C,path='/app.js')[0],401);self.assertFalse(d.calls)

 def test_configuration_mapping_optional_and_bootstrap_denied(self):
  root=Path(__file__).resolve().parent
  h=hashlib.sha256((root/'SHA256SUMS').read_bytes()).hexdigest()
  env={'P34_EXPECTED_FALLBACK_ADAPTER_SHA256':h,'RENDER':'true','RENDER_SERVICE_TYPE':'web',
   'RENDER_SERVICE_ID':'srv-test','P34_EXPECTED_RENDER_SERVICE_ID':'srv-test',
   'RENDER_GIT_COMMIT':'c'*40,'P34_EXPECTED_FALLBACK_COMMIT':'c'*40,
   'RENDER_GIT_REPO_SLUG':'example/fixture','P34_EXPECTED_FALLBACK_REPO':'example/fixture',
   'RENDER_EXTERNAL_HOSTNAME':O[8:],'P34_FALLBACK_MODE':'bootstrap-closed'}
  self.assertIsInstance(configured(env),Bootstrap)
  for value in ('','b'*64):
   with self.assertRaises(Closed): configured({**env,'P34_EXPECTED_MAPPING_SHA256':value})
  f=OTPFixture();f.auth=ManagedOwner(B,O,U,UP,E,f.call)
  owner={**env,'P34_FALLBACK_MODE':'app-owner-review','P34_RUNTIME_MODE':'owner-test',
   'P34_AUTH_BASE':B,'P34_OWNER_USER_ID':U,'P34_OWNER_EMAIL':E,'P34_AUTH_COOKIE_NAME':UP,
   'P34_READ_DSN':'synthetic only','P34_SOURCE_SHA256':H,'P34_TARGET_MESSAGES':'4',
   'P34_EXPECTED_SOURCE_PROJECT_ID':SOURCE_PROJECT}
  with patch('render_only.ManagedOwner',return_value=f.auth),patch('render_only.postgres_connector',return_value=lambda:DB()) as connector:
   for value in ('', 'B'*64,'b'*63,'b'*64+'\n'):
    with self.assertRaises(Closed): configured({**owner,'P34_EXPECTED_MAPPING_SHA256':value})
   self.assertFalse(connector.called)
   self.assertIsNone(configured(owner).db.expected_mapping_sha)
   self.assertEqual(configured({**owner,'P34_EXPECTED_MAPPING_SHA256':'b'*64}).db.expected_mapping_sha,'b'*64)
   # Optional Control Center admission failure must not prevent startup of the existing approved dashboard.
   from p34.control_center import PIN
   with patch('p34.control_center._read_fixed_file',side_effect=RuntimeError('FICTIONAL_VALUE_NEVER_EXPOSE')) as readfile:
    marks=[];a=configured({**owner,PIN:'b'*64},lambda x,y:marks.append((x,y)))
    self.assertFalse(readfile.called);self.assertEqual(marks,[('BASE_CHECKSUM','BEGIN'),('BASE_CHECKSUM','PASS'),('ADAPTER_CHECKSUM','BEGIN'),('ADAPTER_CHECKSUM','PASS'),('SERVICE_IDENTITY','BEGIN'),('SERVICE_IDENTITY','PASS'),('READER_PINS','BEGIN'),('READER_PINS','PASS'),('AUTH_CONSTRUCTOR','BEGIN'),('AUTH_CONSTRUCTOR','PASS'),('OPTIONAL_BINDING','BEGIN'),('OPTIONAL_BINDING','DEFERRED'),('OPTIONAL_BINDING','PASS'),('PORTFOLIO_CONSTRUCTOR','BEGIN'),('PORTFOLIO_CONSTRUCTOR','PASS'),('APP_CONSTRUCTOR','BEGIN'),('APP_CONSTRUCTOR','PASS')])
    self.assertEqual(self.req(a,path='/')[0],200)
    self.assertEqual(self.req(a,{'action':'read','operation':'project_control_center','args':{}})[0],401);self.assertFalse(readfile.called)
    self.req(a,{'action':'signin-code-send','email':E})
    self.assertEqual(self.req(a,{'action':'signin-code-confirm','email':E,'otp':'987654'})[0],200)
    self.assertEqual(self.req(a,{'action':'read','operation':'summary','args':{}},C)[0],200);self.assertFalse(readfile.called)
    r=self.req(a,{'action':'read','operation':'project_control_center','args':{}},C)
    self.assertEqual(json.loads(r[2])['admission_reason'],'INTERNAL');self.assertNotIn(b'FICTIONAL_VALUE',r[2]);readfile.assert_called_once();self.assertEqual(marks[-2:],[('CONTROL_FILE','BEGIN'),('CONTROL_FILE','INTERNAL')])
   with self.assertRaises(Closed):configured({**env,PIN:'b'*64})
   with self.assertRaises(Closed):configured({**owner,PIN:'b'*64,'P34_EXPECTED_FALLBACK_COMMIT':'d'*40})
   with self.assertRaises(Closed): configured({**owner,'P34_RUNTIME_MODE':'owner-verification','P34_EXPECTED_MAPPING_SHA256':'b'*64})

 def test_startup_markers_allowlist_and_bind_success_failure(self):
  buf=io.StringIO()
  with patch('render_only.sys.stderr',buf):
   startup_mark('BIND','PASS');startup_mark('CONTROL_FILE','HASH_MISMATCH');startup_mark('FICTIONAL_PATH_SECRET','PASS');startup_mark('BIND','FICTIONAL_CREDENTIAL')
  self.assertEqual(buf.getvalue(),'P34_STARTUP BIND PASS\nP34_STARTUP CONTROL_FILE HASH_MISMATCH\n')
  marks=[]
  class FakeServer:
   def __init__(self,*a):pass
   def serve_forever(self):pass
   def server_close(self):pass
  with patch('render_only.ThreadingHTTPServer',FakeServer):
   serve(object(),diagnostic=lambda a,b:marks.append((a,b)))
  self.assertEqual(marks,[('BIND','BEGIN'),('BIND','PASS')])
  class BadServer:
   def __init__(self,*a):raise OSError('FICTIONAL_NETWORK_DETAIL')
  marks=[]
  with patch('render_only.ThreadingHTTPServer',BadServer):
   with self.assertRaises(OSError):serve(object(),diagnostic=lambda a,b:marks.append((a,b)))
  self.assertEqual(marks,[('BIND','BEGIN'),('BIND','DENIED')])
 def test_bound_exact_p32_scope_and_manifest_denial(self):
  class EvidenceDB(DB):
   def execute(self,sql,p=()):
    if 'p34_project_evidence' not in sql:return super().execute(sql,p)
    self.calls.append((sql,p));self.rows=[]
    if 'FROM p34_project_evidence.manifest' in sql:self.rows=[(self.manifest,H,SOURCE_PROJECT)]
    elif 'approved_mapping_counts' in sql:self.rows=[(1,)] if p[0]=='P32' else []
    elif 'SELECT count(*)' in sql:self.rows=[(1,1)] if p[0]=='P32' else [(0,0)]
    elif p[0]=='P32':self.rows=[('P32','c','n','user',hashlib.sha256(self.body.encode()).hexdigest(),'APPROVED_PRIMARY',*(['d'*64]*4),1,'Synthetic title',self.body)]
  a,f,_,_=self.fixtures();d=EvidenceDB();d.manifest='b'*64
  a.db=Portfolio(lambda:d,H,4,SOURCE_PROJECT,'b'*64)
  def req(project):return {'action':'read','operation':'project_evidence_search','args':{'project_id':project,'q':'synthetic','offset':0}}
  self.assertEqual(self.req(a,req('P32'))[0],401);self.assertFalse(d.calls)
  f.active=True
  r=self.req(a,req('P32'),C);self.assertEqual(r[0],200)
  b=json.loads(r[2]);self.assertEqual(b['status'],'APPROVED_HISTORICAL_MATCHES');self.assertEqual(b['evidence'][0]['project_id'],'P32');self.assertNotIn('body_text',b['evidence'][0]);self.assertFalse(b['execution_authorized'])
  self.assertEqual(json.loads(self.req(a,req('P01'),C)[2])['status'],'NO_APPROVED_MATCH')
  browse={'action':'read','operation':'project_evidence_browse','args':{'project_id':'P32','offset':0}}
  result=json.loads(self.req(a,browse,C)[2]);self.assertEqual(result['page_verified_nodes'],1);self.assertEqual(result['evidence'][0]['project_id'],'P32')
  self.assertNotIn('body_text',result['evidence'][0]);self.assertEqual(self.req(a,{**browse,'args':{'project_id':'P32','offset':0,'extra':True}},C)[0],503)
  d.manifest='c'*64
  self.assertEqual(self.req(a,req('P32'),C)[0],503)
  self.assertEqual(self.req(a,{'action':'read','operation':'search','args':{'q':'synthetic'}},C)[0],200)
  a.db=Portfolio(lambda:d,H,4,SOURCE_PROJECT)
  self.assertEqual(json.loads(self.req(a,req('P32'),C)[2])['status'],'PROJECT_EVIDENCE_NOT_BOUND')
  self.assertEqual(self.req(a,{'action':'logout'},C)[0],200)
  self.assertEqual(self.req(a,req('P32'),C)[0],401)


 def test_explorer_server_pins_paired_and_bootstrap_denied(self):
  import test_historical_explorer as hx
  from test_provider_binding_parity import BASE_DSN,ISOLATED_DSN,ISOLATED_HOST,ISOLATED
  from p34.binding_pins import ISOLATED_DSN_KEY,ISOLATED_ENDPOINT_KEY
  root=Path(__file__).resolve().parent
  h=hashlib.sha256((root/'SHA256SUMS').read_bytes()).hexdigest()
  env={'P34_EXPECTED_FALLBACK_ADAPTER_SHA256':h,'RENDER':'true','RENDER_SERVICE_TYPE':'web',
   'RENDER_SERVICE_ID':'srv-test','P34_EXPECTED_RENDER_SERVICE_ID':'srv-test',
   'RENDER_GIT_COMMIT':'c'*40,'P34_EXPECTED_FALLBACK_COMMIT':'c'*40,
   'RENDER_GIT_REPO_SLUG':'example/fixture','P34_EXPECTED_FALLBACK_REPO':'example/fixture',
   'RENDER_EXTERNAL_HOSTNAME':O[8:],'P34_FALLBACK_MODE':'bootstrap-closed'}
  k1='P34_EXPECTED_REVIEW_PROJECTION_SHA256';k2='P34_EXPECTED_ATTACHMENT_SNAPSHOT_SHA256';k3='P34_EXPECTED_INCREMENT_FIXTURE_SHA256'
  pins={k1:hx.P,k2:hx.A,**ISOLATED}
  for k in (k1,k2,k3,ISOLATED_DSN_KEY,ISOLATED_ENDPOINT_KEY):
   for value in ('',hx.P):
    with self.assertRaises(Closed):configured({**env,k:value})
  f=OTPFixture();f.auth=ManagedOwner(B,O,U,UP,E,f.call);d=hx.ExplorerDB()
  owner={**env,'P34_FALLBACK_MODE':'app-owner-review','P34_RUNTIME_MODE':'owner-test',
   'P34_AUTH_BASE':B,'P34_OWNER_USER_ID':U,'P34_OWNER_EMAIL':E,'P34_AUTH_COOKIE_NAME':UP,
   'P34_READ_DSN':BASE_DSN,'P34_SOURCE_SHA256':H,'P34_TARGET_MESSAGES':'4',
   'P34_EXPECTED_SOURCE_PROJECT_ID':SOURCE_PROJECT,'P34_EXPECTED_MAPPING_SHA256':hx.M}
  with patch('render_only.ManagedOwner',return_value=f.auth) as auth,patch('render_only.postgres_connector',return_value=lambda:d) as connector:
   for bad in ({k1:hx.P},{k2:hx.A},{k1:'',k2:hx.A},{k1:hx.P,k2:'A'*64},{k1:hx.P,k2:None},{**pins,k3:hx.I},{k3:''},{ISOLATED_DSN_KEY:''},{ISOLATED_ENDPOINT_KEY:''},{k1:hx.P,k2:hx.A},{**pins,ISOLATED_ENDPOINT_KEY:'ep-foreign.neon.tech'},{**pins,ISOLATED_DSN_KEY:BASE_DSN}):
    with self.assertRaises(Closed):configured({**owner,**bad})
   with self.assertRaises(Closed):configured({**{k:v for k,v in owner.items() if k!='P34_EXPECTED_MAPPING_SHA256'},**pins})
   self.assertFalse(auth.called);self.assertFalse(connector.called)
   a=configured(owner);connector.assert_called_once_with(BASE_DSN,expected_endpoint=None);connector.reset_mock();self.assertIsNone(a.db.expected_review_projection_sha);self.assertIsNone(a.db.expected_attachment_snapshot_sha);self.assertIsNone(a.db.expected_increment_fixture_sha)
   f.active=True
   def read(op,args):return {'action':'read','operation':op,'args':args}
   typed=read('typed_graph',{'project_id':'P32','offset':0});attach=read('attachment_summary',{});inc=read('increment_summary',{})
   for req in (typed,attach,inc,read('overlay_workstreams',{}),read('source_associations',{})):self.assertTrue(json.loads(self.req(a,req,C)[2])['status'].endswith('_NOT_BOUND'))
   self.assertFalse(any('p34_intelligence.' in sql or 'p34_attachment_review.' in sql or 'p34_increment.' in sql or 'p34_registry_overlay_review.' in sql or 'p34_source_association_review.' in sql for sql,_ in d.calls))
   a=configured({**owner,**pins});connector.assert_called_once_with(ISOLATED_DSN,expected_endpoint=ISOLATED_HOST)
   self.assertEqual(a.db.expected_review_projection_sha,hx.P);self.assertEqual(a.db.expected_attachment_snapshot_sha,hx.A);self.assertIsNone(a.db.expected_increment_fixture_sha)
   before=len(d.calls);self.assertEqual(self.req(a,typed)[0],401);self.assertEqual(len(d.calls),before)
   r=self.req(a,typed,C);self.assertEqual(r[0],200);body=json.loads(r[2]);self.assertEqual(body['items'][0]['project_id'],'P32');self.assertFalse(body['execution_authorized']);self.assertNotIn('body_text',body['items'][0])
   r=self.req(a,attach,C);self.assertEqual(json.loads(r[2])['counts']['unresolved_refs'],1)
   self.assertEqual(json.loads(self.req(a,inc,C)[2])['status'],'INCREMENT_METADATA_NOT_BOUND')
   self.assertFalse(any('p34_increment.' in sql for sql,_ in d.calls))
   d.foreign=True;self.assertEqual(self.req(a,typed,C)[0],503);d.foreign=False
   d.bound=False;self.assertEqual(self.req(a,typed,C)[0],503);self.assertEqual(json.loads(self.req(a,attach,C)[2])['status'],'ATTACHMENT_METADATA_NOT_BOUND')
   self.assertEqual(self.req(a,{'action':'logout'},C)[0],200);self.assertEqual(self.req(a,attach,C)[0],401)


 def test_dormant_future_pair_owner_only_and_no_new_schema_default(self):
  from test_provider_binding_parity import BASE_DSN,ISOLATED_DSN,ISOLATED_HOST,ISOLATED,PAIR,DORMANT,DORMANT_PIN_KEYS,M,OVERLAY_FIXTURE,ASSOCIATION_FIXTURE,DormantDB
  root=Path(__file__).resolve().parent
  h=hashlib.sha256((root/'SHA256SUMS').read_bytes()).hexdigest()
  env={'P34_EXPECTED_FALLBACK_ADAPTER_SHA256':h,'RENDER':'true','RENDER_SERVICE_TYPE':'web','RENDER_SERVICE_ID':'srv-test','P34_EXPECTED_RENDER_SERVICE_ID':'srv-test','RENDER_GIT_COMMIT':'c'*40,'P34_EXPECTED_FALLBACK_COMMIT':'c'*40,'RENDER_GIT_REPO_SLUG':'example/fixture','P34_EXPECTED_FALLBACK_REPO':'example/fixture','RENDER_EXTERNAL_HOSTNAME':O[8:],'P34_FALLBACK_MODE':'bootstrap-closed'}
  for key in DORMANT_PIN_KEYS:
   for value in ('',DORMANT[key]):
    with self.assertRaises(Closed):configured({**env,key:value})
  f=OTPFixture();f.auth=ManagedOwner(B,O,U,UP,E,f.call);d=DormantDB()
  owner={**env,'P34_FALLBACK_MODE':'app-owner-review','P34_RUNTIME_MODE':'owner-test','P34_AUTH_BASE':B,'P34_OWNER_USER_ID':U,'P34_OWNER_EMAIL':E,'P34_AUTH_COOKIE_NAME':UP,'P34_READ_DSN':BASE_DSN,'P34_SOURCE_SHA256':H,'P34_TARGET_MESSAGES':'4','P34_EXPECTED_SOURCE_PROJECT_ID':SOURCE_PROJECT,'P34_EXPECTED_MAPPING_SHA256':M}
  with patch('render_only.ManagedOwner',return_value=f.auth) as auth,patch('render_only.postgres_connector',return_value=lambda:d) as connector:
   for bad in (DORMANT,{**PAIR,**ISOLATED,DORMANT_PIN_KEYS[0]:''},{**PAIR,**ISOLATED,**DORMANT,DORMANT_PIN_KEYS[-1]:'bad'},{**PAIR,**ISOLATED,**DORMANT,'P34_RUNTIME_MODE':'owner-verification'}):
    with self.assertRaises(Closed):configured({**owner,**bad})
   self.assertFalse(auth.called);self.assertFalse(connector.called)
   a=configured({**owner,**PAIR,**ISOLATED});connector.assert_called_once_with(ISOLATED_DSN,expected_endpoint=ISOLATED_HOST);connector.reset_mock()
   self.assertIsNone(a.db.expected_workstream_overlay_pins);self.assertIsNone(a.db.expected_source_association_pins)
   f.active=True
   def read(op,args=None):return {'action':'read','operation':op,'args':args or {}}
   for op in ('overlay_workstreams','source_associations'):
    self.assertTrue(json.loads(self.req(a,read(op),C)[2])['status'].endswith('_NOT_BOUND'))
   self.assertFalse(any('p34_registry_overlay_review.' in sql or 'p34_source_association_review.' in sql for sql,_ in d.calls))
   a=configured({**owner,**PAIR,**ISOLATED,**DORMANT});connector.assert_called_once_with(ISOLATED_DSN,expected_endpoint=ISOLATED_HOST)
   self.assertEqual(a.db.expected_workstream_overlay_pins,OVERLAY_FIXTURE);self.assertEqual(a.db.expected_source_association_pins,ASSOCIATION_FIXTURE);self.assertIsNone(a.db.expected_increment_fixture_sha)
   before=len(d.calls)
   for op in ('overlay_workstreams','source_associations'):
    self.assertEqual(self.req(a,read(op))[0],401)
   self.assertEqual(len(d.calls),before)
   for op,status in (('overlay_workstreams','WORKSTREAM_OVERLAY_REVIEWED'),('source_associations','SOURCE_ASSOCIATION_CANDIDATES')):
    r=self.req(a,read(op),C);self.assertEqual(r[0],200);body=json.loads(r[2]);self.assertEqual(body['status'],status);self.assertFalse(body['execution_authorized'])
    self.assertEqual(self.req(a,read(op,{'rowset_sha':M}),C)[0],503)
   d.bad='wrong_pin'
   for op in ('overlay_workstreams','source_associations'):
    r=self.req(a,read(op),C);self.assertEqual(r[0],503);self.assertEqual(json.loads(r[2]),{'status':'PRIVATE_RUNTIME_CLOSED'})
   d.bad=None;self.assertEqual(self.req(a,{'action':'logout'},C)[0],200);self.assertEqual(self.req(a,read('source_associations'),C)[0],401)

if __name__=='__main__':unittest.main()
