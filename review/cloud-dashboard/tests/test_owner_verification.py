import unittest,json,os
from unittest.mock import patch
from test_cloud import Fixture,U,E,O,B,UP,C
from p34.auth import VerificationOwner,COOKIE
from p34.http import handler,configured
from p34.backend import Closed

class OwnerFixture(Fixture):
 def __init__(self):
  super().__init__();self.verified=False;self.sent=False;self.used=False
  self.auth=VerificationOwner(B,O,U,UP,E,self.call)
 def call(self,url,method,headers,body):
  if url.endswith('/email-otp/send-verification-otp'):
   self.calls.append((url,method));assert method=='POST' and json.loads(body)=={'email':E,'type':'email-verification'}
   assert 'Cookie' not in headers;self.sent=True
   return 200,{},b'{"success":true}'
  if url.endswith('/email-otp/verify-email'):
   self.calls.append((url,method));assert method=='POST' and 'Cookie' not in headers
   d=json.loads(body);assert d['email']==E
   if not self.sent or self.used or d['otp']!='123456':return 401,{},b'{"error":"synthetic denied"}'
   self.used=True;self.verified=True
   return 200,{'set-cookie':[UP+'='+C+'; Secure']},b'{"status":true,"token":"unreturned synthetic"}'
  return super().call(url,method,headers,body)

class TestOwnerVerification(unittest.TestCase):
 def req(self,f,b,c=None,origin=O,db=None):
  h={'origin':origin,'host':O[8:],'content-type':'application/json'}
  if c:h['cookie']=COOKIE+'='+c
  return handler('POST','/api/portfolio',h,json.dumps(b).encode(),f.auth,db)
 def test_explicit_owner_email_flow_no_private_access(self):
  f=OwnerFixture();self.assertEqual(self.req(f,{'action':'commissioning-mode'})[0],200);self.assertFalse(f.calls)
  r=self.req(f,{'action':'login','email':E,'password':'synthetic'});self.assertEqual(r[0],401)
  self.assertFalse(f.sent)
  r=self.req(f,{'action':'verification-send','email':E});self.assertEqual(r[0],200)
  r=self.req(f,{'action':'verification-confirm','email':E,'otp':'123456'});self.assertEqual(r[0],200)
  self.assertNotIn('Set-Cookie',r[1]);self.assertNotIn(b'token',r[2]);self.assertNotIn(C.encode(),r[2])
  self.assertEqual(self.req(f,{'action':'session'})[0],401)
  self.assertEqual(self.req(f,{'action':'login','email':E,'password':'synthetic'})[0],200)
  self.assertEqual(self.req(f,{'action':'session'},C)[0],200)
  class Forbidden:
   def read(self,*args):raise AssertionError('private DB accessed')
  self.assertEqual(self.req(f,{'action':'read','operation':'summary','args':{}},C,db=Forbidden())[0],403)
  self.assertEqual(self.req(f,{'action':'logout'},C)[0],200)
  self.assertEqual(self.req(f,{'action':'session'},C)[0],401)
 def test_foreign_origin_and_identity_do_not_send(self):
  for b,origin in [({'action':'verification-send','email':E},'https://evil.invalid'),({'action':'verification-send','email':'foreign@example.test'},O),({'action':'verification-confirm','email':'foreign@example.test','otp':'123456'},O),({'action':'verification-send','email':E,'type':'sign-in'},O)]:
   f=OwnerFixture();self.assertGreaterEqual(self.req(f,b,origin=origin)[0],400);self.assertFalse(f.calls)
 def test_wrong_expired_replayed_code(self):
  f=OwnerFixture();self.req(f,{'action':'verification-send','email':E})
  self.assertEqual(self.req(f,{'action':'verification-confirm','email':E,'otp':'000000'})[0],401);self.assertFalse(f.verified)
  self.assertEqual(self.req(f,{'action':'verification-confirm','email':E,'otp':'123456'})[0],200)
  self.assertEqual(self.req(f,{'action':'verification-confirm','email':E,'otp':'123456'})[0],401)
 def test_invalid_or_active_cookie_no_provider(self):
  f=OwnerFixture()
  self.assertEqual(self.req(f,{'action':'verification-confirm','email':E,'otp':'abc'})[0],400)
  self.assertEqual(self.req(f,{'action':'verification-send','email':E},C)[0],400)
  self.assertFalse(f.calls)
 def test_no_signup_or_reset_or_arbitrary_provider_path(self):
  for a in ('signup','reset','email-otp','verify-email','sign-in/email-otp'):
   f=OwnerFixture();self.assertGreaterEqual(self.req(f,{'action':a,'email':E})[0],400);self.assertFalse(f.calls)
 def test_dashboard_mode_cannot_invoke_verification(self):
  f=Fixture();self.assertEqual(self.req(f,{'action':'verification-send','email':E})[0],401);self.assertFalse(f.calls)
 def test_config_no_database_or_untrusted_host(self):
  env={'VERCEL':'1','VERCEL_DEPLOYMENT_ID':'dpl_test','VERCEL_URL':O[8:],'VERCEL_ENV':'preview','VERCEL_TARGET_ENV':'preview','VERCEL_PROJECT_ID':'prj_test','P34_EXPECTED_PROJECT_ID':'prj_test','P34_RUNTIME_MODE':'owner-verification','P34_AUTH_BASE':B,'P34_AUTH_COOKIE_NAME':UP,'P34_OWNER_EMAIL':E,'P34_OWNER_USER_ID':U}
  with patch.dict(os.environ,env,clear=True),patch('p34.http.postgres_connector',side_effect=AssertionError('DB')):
   a,db=configured();self.assertIsInstance(a,VerificationOwner);self.assertIsNone(db)
   for k,v in [('P34_READ_DSN','forbidden'),('P34_SOURCE_SHA256','forbidden'),('P34_TARGET_MESSAGES','1'),('P34_EXPECTED_SOURCE_PROJECT_ID','synthetic-project-12345678'),('P34_EXPECTED_MAPPING_SHA256','a'*64),('VERCEL_ENV','production'),('VERCEL_TARGET_ENV','production'),('VERCEL_PROJECT_ID','prj_other'),('VERCEL_URL','evil.invalid'),('P34_RUNTIME_MODE','disabled')]:
    with patch.dict(os.environ,{k:v}):
     with self.assertRaises(Closed):configured()
if __name__=='__main__':unittest.main()
