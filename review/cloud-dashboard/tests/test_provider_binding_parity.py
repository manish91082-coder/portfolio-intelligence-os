"""Vercel+shared Render pin validation and scoped synthetic HTTP reads; no provider calls."""
import json,os,unittest
from unittest.mock import patch
from p34.binding_pins import review_pins,review_connection,dormant_reader_pins,OVERLAY_PIN_KEYS,ASSOCIATION_PIN_KEYS,DORMANT_PIN_KEYS,DATA_PIN_KEYS,MAPPING_PIN,PROJECTION_PIN,ATTACHMENT_PIN,INCREMENT_PIN,ISOLATED_DSN_KEY,ISOLATED_ENDPOINT_KEY
from p34.http import configured,handler
from p34.backend import Closed
from p34.auth import VerificationOwner,COOKIE
from test_cloud import Fixture,U,E,H,O,B,C,UP,SOURCE_PROJECT
from test_historical_explorer import ExplorerDB,P,M,A,I
from test_workstream_overlay import OverlayDB,PINS as OVERLAY_FIXTURE
from test_source_association import AssocDB,PINS as ASSOCIATION_FIXTURE
from test_cloud import DB
BASE_DSN='postgresql://p34_dashboard_reader:synthetic-only@ep-fixture-base.c-1.us-west-2.aws.neon.tech/portfolio?sslmode=verify-full&channel_binding=require'
ISOLATED_HOST='ep-fixture-isolated.c-1.us-west-2.aws.neon.tech'
ISOLATED_DSN=BASE_DSN.replace('ep-fixture-base.c-1.us-west-2.aws.neon.tech',ISOLATED_HOST)
ISOLATED={ISOLATED_DSN_KEY:ISOLATED_DSN,ISOLATED_ENDPOINT_KEY:ISOLATED_HOST}
ENV={'VERCEL':'1','VERCEL_DEPLOYMENT_ID':'dpl_test','VERCEL_URL':O[8:],'VERCEL_ENV':'preview','VERCEL_TARGET_ENV':'preview','VERCEL_PROJECT_ID':'prj_test','P34_EXPECTED_PROJECT_ID':'prj_test','P34_RUNTIME_MODE':'owner-test','P34_AUTH_BASE':B,'P34_AUTH_COOKIE_NAME':UP,'P34_OWNER_EMAIL':E,'P34_OWNER_USER_ID':U,'P34_READ_DSN':BASE_DSN,'P34_SOURCE_SHA256':H,'P34_TARGET_MESSAGES':'2','P34_EXPECTED_SOURCE_PROJECT_ID':SOURCE_PROJECT}
PAIR={PROJECTION_PIN:P,ATTACHMENT_PIN:A}
DORMANT=dict(zip(DORMANT_PIN_KEYS,('1','1'*64,'2'*64,'3'*64,'1','1'*64,'2'*64)))
class DormantDB(DB):
 def __init__(self):
  super().__init__();self.bad=None;self.summary_calls=0
 def execute(self,sql,p=()):
  if 'p34_registry_overlay_review.' in sql:return OverlayDB.execute(self,sql,p)
  if 'p34_source_association_review.' in sql:return AssocDB.execute(self,sql,p)
  return super().execute(sql,p)

class TestProviderBindingParity(unittest.TestCase):
 def test_shared_exact_pin_matrix(self):
  self.assertEqual(review_pins({}),(None,None,None))
  self.assertEqual(review_pins({MAPPING_PIN:M}),(M,None,None))
  self.assertEqual(review_pins({MAPPING_PIN:M,**PAIR}),(M,P,A))
  for env in ({PROJECTION_PIN:P},{ATTACHMENT_PIN:A},PAIR,{MAPPING_PIN:M,PROJECTION_PIN:'',ATTACHMENT_PIN:A},{MAPPING_PIN:M,PROJECTION_PIN:P,ATTACHMENT_PIN:'A'*64},{MAPPING_PIN:''},{MAPPING_PIN:None},{INCREMENT_PIN:''},{MAPPING_PIN:M,**PAIR,INCREMENT_PIN:I}):
   with self.assertRaises(Closed):review_pins(env)
 def test_owner_verification_mode_rejects_all_binding_pins_even_empty(self):
  verifier={k:v for k,v in ENV.items() if k not in ('P34_READ_DSN','P34_SOURCE_SHA256','P34_TARGET_MESSAGES','P34_EXPECTED_SOURCE_PROJECT_ID')}
  verifier['P34_RUNTIME_MODE']='owner-verification'
  with patch.dict(os.environ,verifier,clear=True),patch('p34.http.postgres_connector',side_effect=AssertionError('DB unavailable in identity mode')) as connector:
   auth,db=configured();self.assertIsInstance(auth,VerificationOwner);self.assertIsNone(db)
   for key in DATA_PIN_KEYS:
    for value in ('',P):
     with patch.dict(os.environ,{key:value}):
      with self.assertRaises(Closed):configured()
   self.assertFalse(connector.called)
 def test_invalid_owner_preview_config_never_creates_auth_or_db(self):
  bad=[PAIR,{MAPPING_PIN:M,PROJECTION_PIN:P},{MAPPING_PIN:M,ATTACHMENT_PIN:A},{MAPPING_PIN:M,PROJECTION_PIN:'bad',ATTACHMENT_PIN:A},{MAPPING_PIN:M,PROJECTION_PIN:P,ATTACHMENT_PIN:''},{MAPPING_PIN:'A'*64,**PAIR},{MAPPING_PIN:M,**PAIR,INCREMENT_PIN:''},{MAPPING_PIN:M,**PAIR,'VERCEL_ENV':'production'},{MAPPING_PIN:M,**PAIR,'VERCEL_TARGET_ENV':'production'},{MAPPING_PIN:M,**PAIR,'VERCEL_PROJECT_ID':'prj_other'}]
  with patch('p34.http.ManagedOwner') as auth,patch('p34.http.postgres_connector') as connector:
   for x in bad:
    with patch.dict(os.environ,{**ENV,**x},clear=True):
     with self.assertRaises(Closed):configured()
   self.assertFalse(auth.called);self.assertFalse(connector.called)
 def fixture(self,extra):
  f=Fixture();d=ExplorerDB()
  with patch.dict(os.environ,{**ENV,**extra},clear=True),patch('p34.http.ManagedOwner',return_value=f.auth),patch('p34.http.postgres_connector',return_value=lambda:d) as connector:
   auth,p=configured()
   if PROJECTION_PIN in extra:connector.assert_called_once_with(ISOLATED_DSN,expected_endpoint=ISOLATED_HOST)
   else:connector.assert_called_once_with(BASE_DSN,expected_endpoint=None)
  return f,d,auth,p
 def read(self,auth,p,op,args,cookie=C):
  h={'origin':O,'host':O[8:],'content-type':'application/json'}
  if cookie:h['cookie']=COOKIE+'='+cookie
  return handler('POST','/api/portfolio',h,json.dumps({'action':'read','operation':op,'args':args}).encode(),auth,p)
 def test_default_unbound_no_new_schema_even_with_mapping(self):
  f,d,a,p=self.fixture({MAPPING_PIN:M});f.active=True
  for op,args in [('typed_graph',{'project_id':'P32','offset':0}),('attachment_summary',{}),('increment_summary',{}),('overlay_workstreams',{}),('source_associations',{})]:
   r=self.read(a,p,op,args);self.assertEqual(r[0],200);self.assertTrue(json.loads(r[2])['status'].endswith('_NOT_BOUND'))
  self.assertFalse(any('p34_intelligence.' in sql or 'p34_attachment_review.' in sql or 'p34_increment.' in sql or 'p34_registry_overlay_review.' in sql or 'p34_source_association_review.' in sql for sql,_ in d.calls))
 def test_bound_owner_exact_scope_3s_readonly_and_increment_closed(self):
  f,d,a,p=self.fixture({MAPPING_PIN:M,**PAIR,**ISOLATED})
  self.assertEqual((p.expected_review_projection_sha,p.expected_attachment_snapshot_sha,p.expected_increment_fixture_sha),(P,A,None))
  args={'project_id':'P32','offset':0}
  self.assertEqual(self.read(a,p,'typed_graph',args,cookie=None)[0],401);self.assertFalse(d.calls)
  f.active=True;r=self.read(a,p,'typed_graph',args);self.assertEqual(r[0],200)
  info=json.loads(r[2]);self.assertEqual(info['items'][0]['project_id'],'P32');self.assertNotIn('body_text',info['items'][0]);self.assertFalse(info['execution_authorized'])
  self.assertTrue(any('REPEATABLE READ, READ ONLY' in sql for sql,_ in d.calls));self.assertIn(("SET LOCAL statement_timeout='3000ms'",()),d.calls)
  r=self.read(a,p,'attachment_summary',{});self.assertEqual(json.loads(r[2])['counts']['unresolved_refs'],1)
  r=self.read(a,p,'increment_summary',{});self.assertEqual(json.loads(r[2])['status'],'INCREMENT_METADATA_NOT_BOUND')
  self.assertFalse(any('p34_increment.' in sql for sql,_ in d.calls))
  d.foreign=True;self.assertEqual(self.read(a,p,'typed_graph',args)[0],503);d.foreign=False
  d.bound=False;self.assertEqual(self.read(a,p,'typed_graph',args)[0],503);self.assertEqual(json.loads(self.read(a,p,'attachment_summary',{})[2])['status'],'ATTACHMENT_METADATA_NOT_BOUND')
  f.active=False;self.assertEqual(self.read(a,p,'attachment_summary',{})[0],401)

 def test_shared_isolated_selector_no_fallback_and_endpoint_match(self):
  base={'P34_READ_DSN':BASE_DSN}
  self.assertEqual(review_connection(base,(M,None,None)),(BASE_DSN,None))
  self.assertEqual(review_connection({**base,**ISOLATED},(M,P,A)),(ISOLATED_DSN,ISOLATED_HOST))
  self.assertEqual(base['P34_READ_DSN'],BASE_DSN)
  for env,pins in [
   ({**base,ISOLATED_DSN_KEY:''},(M,None,None)),({**base,ISOLATED_ENDPOINT_KEY:''},(M,None,None)),
   (base,(M,P,A)),({**base,ISOLATED_DSN_KEY:ISOLATED_DSN},(M,P,A)),({**base,ISOLATED_ENDPOINT_KEY:ISOLATED_HOST},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_DSN_KEY:BASE_DSN},(M,P,A)),({**base,**ISOLATED,'P34_READ_DSN':ISOLATED_DSN},(M,P,A)),
   ({**base,**ISOLATED,'P34_READ_DSN':ISOLATED_DSN.replace('ep-fixture-isolated.','ep-fixture-isolated-pooler.')},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_ENDPOINT_KEY:'ep-foreign.neon.tech'},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_DSN_KEY:ISOLATED_DSN.replace('p34_dashboard_reader','owner')},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_DSN_KEY:ISOLATED_DSN.replace('/portfolio','/other')},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_DSN_KEY:ISOLATED_DSN.replace('verify-full','require')},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_DSN_KEY:ISOLATED_DSN.replace('channel_binding=require','channel_binding=prefer')},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_DSN_KEY:ISOLATED_DSN+'&host=foreign.invalid'},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_DSN_KEY:ISOLATED_DSN.replace(ISOLATED_HOST,ISOLATED_HOST.upper())},(M,P,A)),
   ({**base,**ISOLATED,ISOLATED_DSN_KEY:ISOLATED_DSN.replace(ISOLATED_HOST,'ep-fixture-isolated-pooler.c-1.us-west-2.aws.neon.tech'),ISOLATED_ENDPOINT_KEY:'ep-fixture-isolated-pooler.c-1.us-west-2.aws.neon.tech'},(M,P,A)),
   ({**ISOLATED},(M,P,A)),({**base,**ISOLATED},(M,None,None))
  ]:
   with self.assertRaises(Closed):review_connection(env,pins)
 def test_invalid_isolated_config_never_constructs_auth_or_db(self):
  with patch('p34.http.ManagedOwner') as auth,patch('p34.http.postgres_connector') as connector:
   for extra in ({ISOLATED_DSN_KEY:''},{ISOLATED_ENDPOINT_KEY:''},{MAPPING_PIN:M,**PAIR}, {MAPPING_PIN:M,**PAIR,**ISOLATED,ISOLATED_ENDPOINT_KEY:'ep-foreign.neon.tech'},{MAPPING_PIN:M,**PAIR,**ISOLATED,ISOLATED_DSN_KEY:BASE_DSN}):
    with patch.dict(os.environ,{**ENV,**extra},clear=True):
     with self.assertRaises(Closed):configured()
   self.assertFalse(auth.called);self.assertFalse(connector.called)


 def test_dormant_all_or_none_strict_profile(self):
  profile={**ENV,MAPPING_PIN:M,**PAIR,**ISOLATED}
  self.assertEqual(dormant_reader_pins(profile,'owner-test',(M,P,A),ISOLATED_HOST),(None,None))
  self.assertEqual(dormant_reader_pins({**profile,**DORMANT},'owner-test',(M,P,A),ISOLATED_HOST),(OVERLAY_FIXTURE,ASSOCIATION_FIXTURE))
  for mask in range(1,(1<<len(DORMANT_PIN_KEYS))-1):
   partial={k:DORMANT[k] for i,k in enumerate(DORMANT_PIN_KEYS) if mask&(1<<i)}
   with self.assertRaises(Closed):dormant_reader_pins({**profile,**partial},'owner-test',(M,P,A),ISOLATED_HOST)
  for key in DORMANT_PIN_KEYS:
   vals=['',None,'0','01','-1','2147483648','1 ','1\n'] if key in (OVERLAY_PIN_KEYS[0],ASSOCIATION_PIN_KEYS[0]) else ['',None,'a'*63,'A'*64,'a'*64+'\n']
   for value in vals:
    with self.assertRaises(Closed):dormant_reader_pins({**profile,**DORMANT,key:value},'owner-test',(M,P,A),ISOLATED_HOST)
  for env,mode,pins,endpoint in [({**profile,**DORMANT},'owner-verification',(M,P,A),ISOLATED_HOST),({**profile,**DORMANT,'P34_RUNTIME_MODE':'owner-verification'},'owner-test',(M,P,A),ISOLATED_HOST),({**ENV,MAPPING_PIN:M,**DORMANT},'owner-test',(M,None,None),None),({**profile,**DORMANT},'owner-test',(M,P,A),'ep-foreign.neon.tech'),({**profile,**DORMANT},'owner-test',(M,P,'e'*64),ISOLATED_HOST),({**profile,**DORMANT,INCREMENT_PIN:''},'owner-test',(M,P,A),ISOLATED_HOST),({**profile,**DORMANT,ISOLATED_DSN_KEY:BASE_DSN},'owner-test',(M,P,A),ISOLATED_HOST)]:
   with self.assertRaises(Closed):dormant_reader_pins(env,mode,pins,endpoint)
 def test_dormant_vercel_scoped_http_default_and_bound(self):
  f=Fixture();d=DormantDB();profile={**ENV,MAPPING_PIN:M,**PAIR,**ISOLATED}
  with patch('p34.http.ManagedOwner',return_value=f.auth) as owner,patch('p34.http.postgres_connector',return_value=lambda:d) as connector:
   for extra in ({**DORMANT},{MAPPING_PIN:M,**DORMANT},{MAPPING_PIN:M,**PAIR,**ISOLATED,OVERLAY_PIN_KEYS[0]:''},{MAPPING_PIN:M,**PAIR,**ISOLATED,**DORMANT,ASSOCIATION_PIN_KEYS[1]:'bad'}):
    with patch.dict(os.environ,{**ENV,**extra},clear=True):
     with self.assertRaises(Closed):configured()
   self.assertFalse(owner.called);self.assertFalse(connector.called)
   with patch.dict(os.environ,profile,clear=True):a,p=configured()
   connector.assert_called_once_with(ISOLATED_DSN,expected_endpoint=ISOLATED_HOST);connector.reset_mock()
   self.assertIsNone(p.expected_workstream_overlay_pins);self.assertIsNone(p.expected_source_association_pins)
   f.active=True
   for op in ('overlay_workstreams','source_associations'):
    self.assertTrue(json.loads(self.read(a,p,op,{})[2])['status'].endswith('_NOT_BOUND'))
   self.assertFalse(any('p34_registry_overlay_review.' in s or 'p34_source_association_review.' in s for s,_ in d.calls))
   with patch.dict(os.environ,{**profile,**DORMANT},clear=True):a,p=configured()
   connector.assert_called_once_with(ISOLATED_DSN,expected_endpoint=ISOLATED_HOST)
   self.assertEqual(p.expected_workstream_overlay_pins,OVERLAY_FIXTURE);self.assertEqual(p.expected_source_association_pins,ASSOCIATION_FIXTURE)
   self.assertEqual((p.expected_mapping_sha,p.expected_review_projection_sha,p.expected_attachment_snapshot_sha,p.expected_increment_fixture_sha),(M,P,A,None))
   before=len(d.calls)
   for op in ('overlay_workstreams','source_associations'):
    self.assertEqual(self.read(a,p,op,{},cookie=None)[0],401)
   self.assertEqual(len(d.calls),before)
   for op,status in (('overlay_workstreams','WORKSTREAM_OVERLAY_REVIEWED'),('source_associations','SOURCE_ASSOCIATION_CANDIDATES')):
    res=self.read(a,p,op,{});self.assertEqual(res[0],200);body=json.loads(res[2]);self.assertEqual(body['status'],status);self.assertFalse(body['execution_authorized'])
    self.assertEqual(self.read(a,p,op,{'manifest_sha':M})[0],503)
   d.bad='wrong_pin'
   for op in ('overlay_workstreams','source_associations'):
    res=self.read(a,p,op,{});self.assertEqual(res[0],503);self.assertEqual(json.loads(res[2]),{'status':'PRIVATE_RUNTIME_CLOSED'})
   d.bad=None;f.active=False;self.assertEqual(self.read(a,p,'source_associations',{})[0],401)

if __name__=='__main__':unittest.main()
