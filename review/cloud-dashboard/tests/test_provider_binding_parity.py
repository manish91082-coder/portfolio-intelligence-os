"""Vercel+shared Render pin validation and scoped synthetic HTTP reads; no provider calls."""
import json,os,unittest
from unittest.mock import patch
from p34.binding_pins import review_pins,MAPPING_PIN,PROJECTION_PIN,ATTACHMENT_PIN,INCREMENT_PIN
from p34.http import configured,handler
from p34.backend import Closed
from p34.auth import VerificationOwner,COOKIE
from test_cloud import Fixture,U,E,H,O,B,C,UP,SOURCE_PROJECT
from test_historical_explorer import ExplorerDB,P,M,A,I
ENV={'VERCEL':'1','VERCEL_DEPLOYMENT_ID':'dpl_test','VERCEL_URL':O[8:],'VERCEL_ENV':'preview','VERCEL_TARGET_ENV':'preview','VERCEL_PROJECT_ID':'prj_test','P34_EXPECTED_PROJECT_ID':'prj_test','P34_RUNTIME_MODE':'owner-test','P34_AUTH_BASE':B,'P34_AUTH_COOKIE_NAME':UP,'P34_OWNER_EMAIL':E,'P34_OWNER_USER_ID':U,'P34_READ_DSN':'synthetic-only','P34_SOURCE_SHA256':H,'P34_TARGET_MESSAGES':'2','P34_EXPECTED_SOURCE_PROJECT_ID':SOURCE_PROJECT}
PAIR={PROJECTION_PIN:P,ATTACHMENT_PIN:A}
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
   for key in (MAPPING_PIN,PROJECTION_PIN,ATTACHMENT_PIN,INCREMENT_PIN):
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
  with patch.dict(os.environ,{**ENV,**extra},clear=True),patch('p34.http.ManagedOwner',return_value=f.auth),patch('p34.http.postgres_connector',return_value=lambda:d):
   auth,p=configured()
  return f,d,auth,p
 def read(self,auth,p,op,args,cookie=C):
  h={'origin':O,'host':O[8:],'content-type':'application/json'}
  if cookie:h['cookie']=COOKIE+'='+cookie
  return handler('POST','/api/portfolio',h,json.dumps({'action':'read','operation':op,'args':args}).encode(),auth,p)
 def test_default_unbound_no_new_schema_even_with_mapping(self):
  f,d,a,p=self.fixture({MAPPING_PIN:M});f.active=True
  for op,args in [('typed_graph',{'project_id':'P32','offset':0}),('attachment_summary',{}),('increment_summary',{})]:
   r=self.read(a,p,op,args);self.assertEqual(r[0],200);self.assertTrue(json.loads(r[2])['status'].endswith('_NOT_BOUND'))
  self.assertFalse(any('p34_intelligence.' in sql or 'p34_attachment_review.' in sql or 'p34_increment.' in sql for sql,_ in d.calls))
 def test_bound_owner_exact_scope_3s_readonly_and_increment_closed(self):
  f,d,a,p=self.fixture({MAPPING_PIN:M,**PAIR})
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
if __name__=='__main__':unittest.main()
