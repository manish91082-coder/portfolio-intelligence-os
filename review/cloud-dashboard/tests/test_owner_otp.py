import unittest,json
import test_owner_verification as helper
from test_owner_verification import OwnerFixture
from test_cloud import Fixture,E,O,UP,C,U,B,DB,H,SOURCE_PROJECT
from p34.auth import ManagedOwner
from p34.backend import Portfolio
class OTPFixture(OwnerFixture):
 def __init__(self):
  super().__init__();self.verified=True;self.signin_sent=False;self.signin_used=False
 def call(self,url,method,headers,body):
  if url.endswith('/email-otp/send-verification-otp') and json.loads(body).get('type')=='sign-in':
   self.calls.append((url,method));assert method=='POST' and 'Cookie' not in headers and json.loads(body)=={'email':E,'type':'sign-in'}
   self.signin_sent=True;return 200,{},b'{"success":true}'
  if url.endswith('/sign-in/email-otp'):
   self.calls.append((url,method));assert method=='POST' and 'Cookie' not in headers
   d=json.loads(body);assert d['email']==E and set(d)=={'email','otp'}
   if not self.signin_sent or self.signin_used or d['otp']!='987654':return 401,{},b'{"error":"denied"}'
   self.signin_used=True;self.active=True
   return 200,{'set-cookie':[UP+'='+C+'; Secure']},b'{"token":"must-not-project"}'
  return super().call(url,method,headers,body)
class TestOwnerOTP(unittest.TestCase):
 def req(self,f,b,c=None,origin=O,db=None):return helper.TestOwnerVerification.req(self,f,b,c,origin,db)
 def test_explicit_owner_otp_signin_current_reload_logout_no_data(self):
  f=OTPFixture();self.assertEqual(self.req(f,{'action':'commissioning-mode'})[0],200);self.assertFalse(f.calls)
  self.assertEqual(self.req(f,{'action':'signin-code-send','email':E})[0],200);self.assertFalse(f.active)
  r=self.req(f,{'action':'signin-code-confirm','email':E,'otp':'987654'})
  self.assertEqual(r[0],200);self.assertIn('HttpOnly',r[1]['Set-Cookie']);self.assertNotIn(b'token',r[2]);self.assertNotIn(C.encode(),r[2])
  self.assertEqual(self.req(f,{'action':'session'},C)[0],200)
  self.assertEqual(self.req(f,{'action':'read','operation':'summary','args':{}},C)[0],403)
  self.assertEqual(self.req(f,{'action':'logout'},C)[0],200);self.assertEqual(self.req(f,{'action':'session'},C)[0],401)
 def test_unverified_foreign_tampered_actor_denies_and_revokes(self):
  for k,v in [('verified',False),('user','foreign'),('foreignjwt',True),('tamper',True)]:
   f=OTPFixture();setattr(f,k,v);self.req(f,{'action':'signin-code-send','email':E})
   r=self.req(f,{'action':'signin-code-confirm','email':E,'otp':'987654'})
   self.assertEqual(r[0],401);self.assertNotIn('Set-Cookie',r[1]);self.assertFalse(f.active)
 def test_wrong_missing_and_replayed_code(self):
  f=OTPFixture();b={'action':'signin-code-confirm','email':E,'otp':'987654'}
  self.assertEqual(self.req(f,b)[0],401);self.req(f,{'action':'signin-code-send','email':E})
  self.assertEqual(self.req(f,{**b,'otp':'000000'})[0],401);self.assertEqual(self.req(f,b)[0],200)
  self.assertEqual(self.req(f,b)[0],401)
 def test_wrong_origin_foreign_owner_active_cookie_and_extra_fields(self):
  cases=[({'action':'signin-code-send','email':E},None,'https://evil.invalid'),({'action':'signin-code-send','email':'foreign@example.test'},None,O),
  ({'action':'signin-code-send','email':E},C,O),({'action':'signin-code-send','email':E,'type':'email-verification'},None,O),
  ({'action':'signin-code-confirm','email':E,'otp':'abc'},None,O),({'action':'signin-code-confirm','email':E,'otp':'987654','name':'unwanted'},None,O)]
  for b,c,o in cases:
   f=OTPFixture();self.assertGreaterEqual(self.req(f,b,c,o)[0],400);self.assertFalse(f.calls)
 def test_normal_dashboard_owner_otp_read_with_mapping_unbound(self):
  f=OTPFixture();f.auth=ManagedOwner(B,O,U,UP,E,f.call);db=DB();p=Portfolio(lambda:db,H,4,SOURCE_PROJECT)
  self.assertEqual(self.req(f,{'action':'signin-code-send','email':E},db=p)[0],200);self.assertFalse(db.calls)
  self.assertEqual(self.req(f,{'action':'signin-code-confirm','email':E,'otp':'987654'},db=p)[0],200);self.assertFalse(db.calls)
  self.assertEqual(self.req(f,{'action':'session'},C,db=p)[0],200)
  r=self.req(f,{'action':'read','operation':'summary','args':{}},C,db=p);self.assertEqual(r[0],200);self.assertEqual(json.loads(r[2])['messages'],2)
  r=self.req(f,{'action':'read','operation':'project_evidence_search','args':{'project_id':'P01','q':'ERP','offset':0}},C,db=p);self.assertEqual(json.loads(r[2])['status'],'PROJECT_EVIDENCE_NOT_BOUND')
  self.assertEqual(self.req(f,{'action':'logout'},C,db=p)[0],200)
  self.assertEqual(self.req(f,{'action':'read','operation':'summary','args':{}},C,db=p)[0],401)
 def test_dashboard_otp_rejects_foreign_verification_and_reset(self):
  f=OTPFixture();f.auth=ManagedOwner(B,O,U,UP,E,f.call)
  for b in ({'action':'password-reset-send','email':E},{'action':'verification-send','email':E},{'action':'signin-code-send','email':'foreign@example.test'}):
   self.assertEqual(self.req(f,b)[0],401)
  self.assertFalse(f.calls)
  f.verified=False;self.req(f,{'action':'signin-code-send','email':E});self.assertEqual(self.req(f,{'action':'signin-code-confirm','email':E,'otp':'987654'})[0],401);self.assertFalse(f.active)
if __name__=='__main__':unittest.main()
