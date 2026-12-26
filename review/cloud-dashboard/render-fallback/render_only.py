"""Separate owner-only application login on native Render Free. Review-only, not platform-private."""
import os,re,time,threading,sys,hashlib
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
BASE_MANIFEST='9d0b5655f1f6fb08b5118cdbca197b7401fc3f32181fb354a372c093ca5cb658'
STATIC={'/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','application/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
def check_base():
 mf=(BASE/'SHA256SUMS').read_bytes()
 if hashlib.sha256(mf).hexdigest()!=BASE_MANIFEST:raise Closed()
 for row in mf.decode().splitlines():
  m=re.fullmatch(r'([a-f0-9]{64})  \./([A-Za-z0-9._/-]+)',row)
  if not m or '..' in m[2].split('/'):raise Closed()
  p=BASE/m[2]
  if p.is_symlink() or p.resolve()!=p or hashlib.sha256(p.read_bytes()).hexdigest()!=m[1]:raise Closed()
def check_adapter(expected):
 root=Path(__file__).resolve().parent;mf=(root/'SHA256SUMS').read_bytes()
 if not re.fullmatch(r'[0-9a-f]{64}',expected or '') or hashlib.sha256(mf).hexdigest()!=expected:raise Closed()
 seen=set()
 for row in mf.decode().splitlines():
  m=re.fullmatch(r'([a-f0-9]{64})  \./([A-Za-z0-9._/-]+)',row)
  if not m or '..' in m[2].split('/') or m[2] in seen:raise Closed()
  seen.add(m[2]);p=root/m[2]
  if p.is_symlink() or p.resolve()!=p or hashlib.sha256(p.read_bytes()).hexdigest()!=m[1]:raise Closed()
def exact_origin(s,pattern):
 u=urlsplit(s)
 if u.scheme!='https' or u.username or u.password or u.port or u.path or u.query or u.fragment or not re.fullmatch(pattern,u.hostname or '') or s!='https://'+u.hostname:raise Closed()
 return s
from p34.auth import ManagedOwner,cookie_value,CLEAR,read_json
from p34.backend import Portfolio,postgres_connector,Closed,string,exact
from p34.http import handler,respond
PUBLIC=Path(__file__).resolve().parent/'public-login'
CSS='text/css; charset=utf-8';HTML='text/html; charset=utf-8';JS='application/javascript; charset=utf-8'
STATIC_HEADERS={'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Robots-Tag':'noindex,nofollow','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"}
class Rate:
 def __init__(self,per_minute,per_day,clock=time.time):self.clock=clock;self.per_minute=per_minute;self.per_day=per_day;self.lock=threading.Lock();self.rows=[]
 def consume(self):
  n=self.clock()
  with self.lock:
   self.rows=[t for t in self.rows if t>n-86400]
   if len(self.rows)>=self.per_day or sum(t>n-60 for t in self.rows)>=self.per_minute:return False
   self.rows.append(n);return True
class App:
 def __init__(self,origin,auth,db,clock=time.time):
  self.origin=exact_origin(origin,r'[a-z0-9-]+\.onrender\.com')
  if auth.origin!=self.origin:raise Closed()
  self.auth,self.db=auth,db;self.rate=Rate(3,10,clock);self.confirm_rate=Rate(5,30,clock)
 def file(self,root,name,typ,cookie=None):
  return 200,{**STATIC_HEADERS,'Content-Type':typ,**({'Set-Cookie':cookie} if cookie else {})},(root/name).read_bytes()
 def request(self,method,path,h,b):
  try:
   if h.get('host')!=self.origin[8:] or '?' in path or 'authorization' in h or 'content-encoding' in h:raise Closed()
   rawcookie=h.get('cookie','');c=cookie_value(rawcookie);had_cookie=any(x.strip().startswith('__Host-p34_session=') for x in rawcookie.split(';'))
   if method=='GET':
    if b:raise Closed()
    if path=='/login.js':return self.file(PUBLIC,'login.js',JS)
    if path=='/login.css':return self.file(PUBLIC,'login.css',CSS)
    if path not in STATIC:raise Closed()
    current=self.auth.current(c)
    if not current:
     if path in ('/','/index.html'):return self.file(PUBLIC,'login.html',HTML,CLEAR if had_cookie else None)
     return respond(401,{'status':'AUTHENTICATION_REQUIRED'},CLEAR if had_cookie else None)
    name,typ=STATIC[path];return self.file(BASE/'public',name,typ)
   if method!='POST' or path!='/api/portfolio' or h.get('origin')!=self.origin or h.get('sec-fetch-site')=='cross-site' or h.get('content-type','').split(';')[0].strip().lower()!='application/json' or not 0<len(b)<=8192:raise Closed()
   a=read_json(b)
   if exact(a,['action','email']) and a['action']=='signin-code-send':
    if c or not string(a['email'],254):return respond(400,{'status':'INVALID'})
    # Don't expose whether an email belongs to the owner. Only real owner can cause an upstream request.
    # This process-local limit is defense in depth; provider's own durable limit remains mandatory.
    if a['email'].casefold()==self.auth.owner_email and self.rate.consume():
     try:self.auth.signin_code_request(a['email'])
     except Exception:pass
    return respond(200,{'status':'SIGNIN_CODE_REQUEST_ACCEPTED'})
   if not isinstance(a,dict) or a.get('action') not in ('signin-code-confirm','session','logout','read'):raise Closed()
   if a.get('action')=='signin-code-confirm' and exact(a,['action','email','otp']) and not c and string(a['email'],254) and a['email'].casefold()==self.auth.owner_email and isinstance(a['otp'],str) and re.fullmatch(r'[0-9]{6}',a['otp']) and not self.confirm_rate.consume():
    return respond(401,{'status':'DENIED'})
   status,headers,body=handler(method,path,h,b,self.auth,self.db)
   if status==401 and had_cookie and 'Set-Cookie' not in headers:headers={**headers,'Set-Cookie':CLEAR}
   return status,headers,body
  except Exception:return respond(403,{'status':'PRIVATE_RUNTIME_CLOSED'})
class Bootstrap:
 """No auth provider or DB constructor until exact identity is reviewed."""
 def __init__(self,origin):self.origin=origin
 def request(self,method,path,h,b):
  if method=='GET' and path=='/healthz' and h.get('host')==self.origin[8:] and not b:return respond(200,{'status':'BOOTSTRAP_CLOSED','source_manifest_sha256':BASE_MANIFEST})
  return respond(503,{'status':'PRIVATE_RUNTIME_CLOSED'})
def configured(env=os.environ):
 check_base();check_adapter(env.get('P34_EXPECTED_FALLBACK_ADAPTER_SHA256'))
 bootstrap=env.get('P34_FALLBACK_MODE')=='bootstrap-closed'
 if env.get('RENDER')!='true' or env.get('RENDER_SERVICE_TYPE')!='web' or not re.fullmatch(r'srv-[a-z0-9]+',env.get('RENDER_SERVICE_ID','')) or (not bootstrap or env.get('P34_EXPECTED_RENDER_SERVICE_ID') is not None) and env.get('RENDER_SERVICE_ID')!=env.get('P34_EXPECTED_RENDER_SERVICE_ID') or not re.fullmatch(r'[0-9a-f]{40}',env.get('RENDER_GIT_COMMIT','')) or env.get('RENDER_GIT_COMMIT')!=env.get('P34_EXPECTED_FALLBACK_COMMIT') or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',env.get('RENDER_GIT_REPO_SLUG','')) or env.get('RENDER_GIT_REPO_SLUG')!=env.get('P34_EXPECTED_FALLBACK_REPO'):raise Closed()
 origin=exact_origin('https://'+env['RENDER_EXTERNAL_HOSTNAME'],r'[a-z0-9-]+\.onrender\.com')
 private=('P34_AUTH_BASE','P34_AUTH_COOKIE_NAME','P34_OWNER_USER_ID','P34_OWNER_EMAIL','P34_READ_DSN','P34_SOURCE_SHA256','P34_TARGET_MESSAGES','P34_EXPECTED_SOURCE_PROJECT_ID','P34_EXPECTED_MAPPING_SHA256','P34_EXPECTED_REVIEW_PROJECTION_SHA256','P34_EXPECTED_ATTACHMENT_SNAPSHOT_SHA256','P34_EXPECTED_INCREMENT_FIXTURE_SHA256')
 if env.get('P34_FALLBACK_MODE')=='bootstrap-closed':
  if env.get('P34_RUNTIME_MODE') not in (None,'bootstrap-closed') or any(k in env for k in private):raise Closed()
  return Bootstrap(origin)
 if env.get('P34_FALLBACK_MODE')!='app-owner-review' or env.get('P34_RUNTIME_MODE')!='owner-test':raise Closed()
 mapping=env.get('P34_EXPECTED_MAPPING_SHA256')
 if mapping is not None and (type(mapping) is not str or not re.fullmatch(r'[0-9a-f]{64}',mapping)):raise Closed()
 # These two reviewed reader bindings are an all-or-none server configuration.
 # Increment metadata/complete-body reader activation is intentionally unsupported here.
 if 'P34_EXPECTED_INCREMENT_FIXTURE_SHA256' in env:raise Closed()
 projection_key='P34_EXPECTED_REVIEW_PROJECTION_SHA256'
 attachment_key='P34_EXPECTED_ATTACHMENT_SNAPSHOT_SHA256'
 projection=env.get(projection_key);attachment=env.get(attachment_key)
 if (projection_key in env)!=(attachment_key in env):raise Closed()
 if projection_key in env and (mapping is None or any(type(v) is not str or not re.fullmatch(r'[0-9a-f]{64}',v) for v in (projection,attachment))):raise Closed()
 a=ManagedOwner(env['P34_AUTH_BASE'],origin,env['P34_OWNER_USER_ID'],env['P34_AUTH_COOKIE_NAME'],env['P34_OWNER_EMAIL'])
 db=Portfolio(postgres_connector(env['P34_READ_DSN']),env['P34_SOURCE_SHA256'],int(env['P34_TARGET_MESSAGES']),env['P34_EXPECTED_SOURCE_PROJECT_ID'],expected_mapping_sha=mapping,expected_review_projection_sha=projection,expected_attachment_snapshot_sha=attachment)
 return App(origin,a,db)
def handler_class(app):
 class H(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def run_request(self):
   try:
    names=['host','authorization','cookie','origin','sec-fetch-site','content-encoding','content-length','content-type','transfer-encoding']
    if self.headers.defects or len(self.headers)>64 or sum(len(k)+len(v) for k,v in self.headers.items())>16384 or any('\r' in v or '\n' in v or '\x00' in v for v in self.headers.values()) or any(len(self.headers.get_all(k,[]))>1 for k in names) or 'transfer-encoding' in self.headers:raise Closed()
    raw=self.headers.get('content-length','0')
    if not re.fullmatch(r'0|[1-9][0-9]{0,3}',raw):raise Closed()
    n=int(raw)
    if n>8192:raise Closed()
    r=app.request(self.command,self.path,{k.lower():v for k,v in self.headers.items()},self.rfile.read(n))
   except Exception:r=respond(403,{'status':'PRIVATE_RUNTIME_CLOSED'})
   status,headers,body=r;self.send_response(status)
   for k,v in headers.items():self.send_header(k,v)
   self.send_header('Content-Length',str(len(body)));self.send_header('Connection','close');self.close_connection=True;self.end_headers();self.wfile.write(body)
  do_GET=run_request;do_POST=run_request
 return H
def serve(app,port=10000):
 H=handler_class(app)
 class BoundedServer(ThreadingHTTPServer):
  request_queue_size=8
  def __init__(self,*a):self.slots=threading.BoundedSemaphore(8);super().__init__(*a)
  def get_request(self):sock,addr=super().get_request();sock.settimeout(8);return sock,addr
  def process_request(self,sock,addr):
   if not self.slots.acquire(blocking=False):self.shutdown_request(sock);return
   try:super().process_request(sock,addr)
   except BaseException:self.slots.release();raise
  def process_request_thread(self,sock,addr):
   try:super().process_request_thread(sock,addr)
   finally:self.slots.release()
 BoundedServer(('0.0.0.0',port),H).serve_forever()
if __name__=='__main__':serve(configured(),int(os.environ.get('PORT','10000')))
