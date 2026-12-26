import unittest,json
import test_owner_verification as owner_fixture
from test_owner_verification import OwnerFixture
from test_cloud import Fixture,U,E,O,B,UP,C
from p34.auth import COOKIE
class ResetFixture(OwnerFixture):
 def __init__(self):
  super().__init__();self.verified=True;self.reset_sent=False;self.reset_used=False;self.password='old-synthetic-password'
 def call(self,url,method,headers,body):
  if url.endswith('/email-otp/request-password-reset'):
   self.calls.append((url,method));assert method=='POST' and 'Cookie' not in headers and json.loads(body)=={'email':E}
   self.reset_sent=True;return 200,{},b'{"success":true}'
  if url.endswith('/email-otp/reset-password'):
   self.calls.append((url,method));assert method=='POST' and 'Cookie' not in headers
   d=json.loads(body);assert d['email']==E
   if not self.reset_sent or self.reset_used or d['otp']!='654321':return 401,{},b'{"error":"denied"}'
   self.reset_used=True;self.password=d['password'];self.active=False
   return 200,{'set-cookie':[UP+'='+C+'; Secure']},b'{"status":true,"token":"must-not-project"}'
  if url.endswith('/sign-in/email') and json.loads(body)['password']!=self.password:return 401,{},b'{}'
  return super().call(url,method,headers,body)
class TestOwnerReset(unittest.TestCase):
 def req(self,f,b,c=None,origin=O,db=None):
  return owner_fixture.TestOwnerVerification.req(self,f,b,c,origin,db)
 def test_explicit_reset_then_new_login_old_session_invalid(self):
  f=ResetFixture();f.active=True
  self.assertEqual(self.req(f,{'action':'commissioning-mode'})[0],200);self.assertFalse(f.calls)
  self.assertEqual(self.req(f,{'action':'password-reset-send','email':E})[0],200)
  r=self.req(f,{'action':'password-reset-confirm','email':E,'otp':'654321','password':'new-synthetic-password'})
  self.assertEqual(r[0],200);self.assertNotIn('Set-Cookie',r[1]);self.assertNotIn(b'token',r[2]);self.assertNotIn(b'password',r[2])
  self.assertEqual(self.req(f,{'action':'session'},C)[0],401)
  self.assertEqual(self.req(f,{'action':'login','email':E,'password':'old-synthetic-password'})[0],401)
  self.assertEqual(self.req(f,{'action':'login','email':E,'password':'new-synthetic-password'})[0],200)
  self.assertEqual(self.req(f,{'action':'session'},C)[0],200)
  self.assertEqual(self.req(f,{'action':'read','operation':'summary','args':{}},C)[0],403)
  self.assertEqual(self.req(f,{'action':'logout'},C)[0],200)
 def test_initial_password_on_existing_verified_credential_without_password(self):
  f=ResetFixture();f.password=None
  self.assertEqual(self.req(f,{'action':'login','email':E,'password':'anything-synthetic'})[0],401)
  self.assertEqual(self.req(f,{'action':'password-reset-send','email':E})[0],200)
  self.assertEqual(self.req(f,{'action':'password-reset-confirm','email':E,'otp':'654321','password':'new-synthetic-password'})[0],200)
  self.assertEqual(self.req(f,{'action':'login','email':E,'password':'new-synthetic-password'})[0],200)
 def test_wrong_expired_replayed_reset_code(self):
  f=ResetFixture();b={'action':'password-reset-confirm','email':E,'otp':'654321','password':'new-synthetic-password'}
  self.assertEqual(self.req(f,b)[0],401)
  self.req(f,{'action':'password-reset-send','email':E})
  self.assertEqual(self.req(f,{**b,'otp':'000000'})[0],401)
  self.assertEqual(f.password,'old-synthetic-password')
  self.assertEqual(self.req(f,b)[0],200)
  self.assertEqual(self.req(f,b)[0],401)
 def test_no_foreign_origin_or_identity_or_active_cookie_or_invalid_fields(self):
  cases=[({'action':'password-reset-send','email':'foreign@example.test'},None,O),
  ({'action':'password-reset-send','email':E},None,'https://evil.invalid'),
  ({'action':'password-reset-send','email':E},C,O),
  ({'action':'password-reset-confirm','email':E,'otp':'654321','password':'short'},None,O),
  ({'action':'password-reset-confirm','email':E,'otp':'abc','password':'new-synthetic-password'},None,O),
  ({'action':'password-reset-send','email':E,'type':'signup'},None,O)]
  for b,c,o in cases:
   f=ResetFixture();self.assertGreaterEqual(self.req(f,b,c,o)[0],400);self.assertFalse(f.calls)
 def test_normal_dashboard_cannot_reset(self):
  f=Fixture();self.assertEqual(self.req(f,{'action':'password-reset-send','email':E})[0],401);self.assertFalse(f.calls)
if __name__=='__main__':unittest.main()
