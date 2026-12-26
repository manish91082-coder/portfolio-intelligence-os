import unittest,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from render_only import App
from test_owner_otp import OTPFixture
from test_cloud import U,E,B,UP,DB,H,SOURCE_PROJECT,C
from p34.auth import ManagedOwner,COOKIE
from p34.backend import Portfolio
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
if __name__=='__main__':unittest.main()
