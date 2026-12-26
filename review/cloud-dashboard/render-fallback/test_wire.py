"""Actual HTTP/1.1 wire parser over a local socketpair, no external network/provider."""
import json,socket,threading,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
import test_render_only as fixture
from test_render_only import O,E,C
from p34.auth import COOKIE
from p34.backend import Closed
from render_only import handler_class,configured
# Reuse setup through helper instance, not duplicated test discovery.
def wire(app,data):
 a,b=socket.socketpair()
 def serve():
  try:handler_class(app)(b,('127.0.0.1',0),object())
  finally:b.close()
 t=threading.Thread(target=serve,daemon=True);t.start()
 a.settimeout(3);a.sendall(data);a.shutdown(socket.SHUT_WR);chunks=[]
 try:
  while True:
   x=a.recv(65536)
   if not x:break
   chunks.append(x)
 finally:a.close();t.join(3)
 raw=b''.join(chunks);assert b'\r\n\r\n' in raw
 head,body=raw.split(b'\r\n\r\n',1);return int(head.split(b' ')[1]),head,body
def get(path='/',headers=()):
 return ('GET '+path+' HTTP/1.1\r\nHost: '+O[8:]+'\r\n'+'\r\n'.join(headers)+('\r\n' if headers else '')+'\r\n').encode()
def post(b,c=None,headers=(),rawlength=None):
 body=json.dumps(b,separators=(',',':')).encode();h=['Host: '+O[8:],'Origin: '+O,'Sec-Fetch-Site: same-origin','Content-Type: application/json','Content-Length: '+(str(len(body)) if rawlength is None else rawlength)]
 if c:h.append('Cookie: '+COOKIE+'='+c)
 return ('POST /api/portfolio HTTP/1.1\r\n'+'\r\n'.join(h+list(headers))+'\r\n\r\n').encode()+body
class WireTests(unittest.TestCase):
 def setup(self):return fixture.TestApp().fixtures()
 def test_wire_duplicate_malformed_and_cross_site_denied_no_upstream(self):
  a,f,d,_=self.setup();action={'action':'signin-code-send','email':E}
  bad=[get('/',('Host: evil.invalid',)),get('/',('Cookie: a=x','Cookie: b=y')),get('/',('MalformedHeader',)),get('/',('Cookie: a=x',' y')),
       post(action,headers=('Content-Length: 0',)),post(action,headers=('Origin: '+O,)),post(action,headers=('Transfer-Encoding: chunked',)),
       post(action,rawlength='+12'),post(action,headers=('Authorization: Bearer synthetic',)),post(action,headers=('Content-Encoding: gzip',))]
  for raw in bad:
   code,_,_=wire(a,raw);self.assertGreaterEqual(code,400)
  cross=post(action).replace(b'Sec-Fetch-Site: same-origin',b'Sec-Fetch-Site: cross-site')
  self.assertEqual(wire(a,cross)[0],403)
  self.assertFalse(f.calls);self.assertFalse(d.calls)
 def test_wire_assets_otp_rate_logout_and_restart_no_cookie_retention(self):
  a,f,d,_=self.setup()
  self.assertEqual(wire(a,get('/app.js'))[0],401)
  self.assertNotIn(b'Set-Cookie',wire(a,get('/'))[1]);self.assertIn(b'Private owner sign-in',wire(a,get('/'))[2])
  self.assertEqual(wire(a,post({'action':'signin-code-send','email':E}))[0],200)
  for _ in range(6):self.assertEqual(wire(a,post({'action':'signin-code-confirm','email':E,'otp':'000000'}))[0],401)
  confirm_calls=[v for v in f.calls if v[0].endswith('/sign-in/email-otp')]
  self.assertEqual(len(confirm_calls),5);self.assertFalse(d.calls)
  # Fresh fixture models provider current state after legitimate sign-in / restart.
  a,f,d,_=self.setup();wire(a,post({'action':'signin-code-send','email':E}))
  r=wire(a,post({'action':'signin-code-confirm','email':E,'otp':'987654'}));self.assertEqual(r[0],200);self.assertIn(b'HttpOnly',r[1])
  self.assertEqual(wire(a,get('/app.js',('Cookie: '+COOKIE+'='+C,)))[0],200)
  self.assertEqual(wire(a,post({'action':'read','operation':'summary','args':{}},C))[0],200)
  r=wire(a,post({'action':'logout'},C));self.assertEqual(r[0],200);self.assertIn(b'Max-Age=0',r[1])
  r=wire(a,get('/app.js',('Cookie: '+COOKIE+'='+C,)));self.assertEqual(r[0],401);self.assertIn(b'Max-Age=0',r[1])
  a2,f2,d2,_=self.setup();r=wire(a2,get('/app.js',('Cookie: '+COOKIE+'='+C,)));self.assertEqual(r[0],401);self.assertFalse(d2.calls)
  self.assertNotIn(b'Set-Cookie',wire(a2,get('/'))[1])
 def test_provider_timeout_and_revocation_no_data(self):
  a,f,d,_=self.setup();wire(a,post({'action':'signin-code-send','email':E}));wire(a,post({'action':'signin-code-confirm','email':E,'otp':'987654'}))
  with patch.object(f.auth,'call',side_effect=TimeoutError()):
   r=wire(a,post({'action':'read','operation':'summary','args':{}},C));self.assertEqual(r[0],401);self.assertIn(b'Max-Age=0',r[1]);self.assertFalse(d.calls)
   r=wire(a,get('/app.js',('Cookie: '+COOKIE+'='+C,)));self.assertEqual(r[0],401)
  a,f,d,_=self.setup()
  with patch.object(f.auth,'call',side_effect=TimeoutError()):
   r=wire(a,post({'action':'signin-code-send','email':E}));self.assertEqual(r[0],200);self.assertNotIn(b'Set-Cookie',r[1])
   r=wire(a,post({'action':'signin-code-confirm','email':E,'otp':'987654'}));self.assertEqual(r[0],503);self.assertNotIn(b'Set-Cookie',r[1])
 def test_closed_bootstrap_exact_metadata_no_private_binding(self):
  env={'RENDER':'true','RENDER_SERVICE_TYPE':'web','RENDER_SERVICE_ID':'srv-synthetic','P34_EXPECTED_RENDER_SERVICE_ID':'srv-synthetic','RENDER_GIT_COMMIT':'a'*40,'P34_EXPECTED_FALLBACK_COMMIT':'a'*40,'RENDER_GIT_REPO_SLUG':'synthetic/fixture','P34_EXPECTED_FALLBACK_REPO':'synthetic/fixture','RENDER_EXTERNAL_HOSTNAME':'p34-fixture.onrender.com','P34_FALLBACK_MODE':'bootstrap-closed','P34_EXPECTED_FALLBACK_ADAPTER_SHA256':hashlib.sha256((Path(__file__).resolve().parent/'SHA256SUMS').read_bytes()).hexdigest()}
  with patch('render_only.ManagedOwner',side_effect=AssertionError('auth constructed')),patch('render_only.postgres_connector',side_effect=AssertionError('DB constructed')):
   initial=dict(env);initial.pop('P34_EXPECTED_RENDER_SERVICE_ID');self.assertEqual(wire(configured(initial),get('/healthz'))[0],200)
   app=configured(env);r=wire(app,get('/healthz'));self.assertEqual(r[0],200);self.assertIn(b'BOOTSTRAP_CLOSED',r[2]);self.assertEqual(wire(app,get('/'))[0],503)
   for change in [{'P34_READ_DSN':'forbidden'},{'P34_OWNER_EMAIL':'forbidden'},{'P34_RUNTIME_MODE':'owner-test'},{'P34_EXPECTED_MAPPING_SHA256':'a'*64},{'RENDER_GIT_COMMIT':'b'*40},{'RENDER_SERVICE_ID':'srv-foreign'},{'P34_EXPECTED_FALLBACK_ADAPTER_SHA256':'b'*64}]:
    with self.assertRaises(Closed):configured({**env,**change})
if __name__=='__main__':unittest.main()
