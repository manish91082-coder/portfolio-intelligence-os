"""Managed auth: actual upstream current session + verified Ed25519 JWT, owner-only."""
import base64,json,re,time
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .backend import Closed
COOKIE='__Host-p34_session'
UUID=re.compile(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\Z')
COOKIE_RE=re.compile(r'[A-Za-z0-9._~%+=/-]{16,4096}\Z')
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
def transport(url,method,headers,body):
 req=Request(url,data=body,headers=headers,method=method)
 try:r=build_opener(NoRedirect()).open(req,timeout=5)
 except HTTPError as exc:r=exc
 with r:
  b=r.read(65537)
  if len(b)>65536:raise Closed()
  return r.status,{k.lower():r.headers.get_all(k) for k in r.headers.keys()},b
def b64(x):
 if not re.fullmatch(r'[A-Za-z0-9_-]+',x):raise Closed()
 b=base64.urlsafe_b64decode(x+'='*((-len(x))%4))
 if base64.urlsafe_b64encode(b).rstrip(b'=').decode()!=x:raise Closed()
 return b
def read_json(raw):
 def unique(pairs):
  d=dict(pairs)
  if len(d)!=len(pairs):raise Closed()
  return d
 return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Closed()))
def pick(h,k):
 v=h.get(k,[])
 return v[0] if len(v)==1 else None
def cookie_value(raw):
 if type(raw) is not str or len(raw)>8192:return None
 a=[v.strip().split('=',1)[1] for v in raw.split(';') if v.strip().startswith(COOKIE+'=')]
 return a[0] if len(a)==1 and COOKIE_RE.fullmatch(a[0]) else None
def set_cookie(v):return COOKIE+'='+v+'; Path=/; Secure; HttpOnly; SameSite=Strict'
CLEAR=set_cookie('')+'; Max-Age=0'
class ManagedOwner:
 def __init__(self,base,origin,owner,upstream,owner_email,call=transport,clock=time.time):
  u=urlsplit(base);o=urlsplit(origin)
  if u.scheme!='https' or not re.fullmatch(r'ep-[a-z0-9-]+\.neonauth\.(?:c-\d+\.)?[a-z0-9-]+\.aws\.neon\.tech',u.hostname or '') or u.path!='/portfolio/auth' or u.username or u.port or u.query or u.fragment or o.scheme!='https' or o.path or o.query or o.fragment or o.username or o.port not in (None,443) or not UUID.fullmatch(owner or '') or not re.fullmatch(r'(?:__Secure-)?[A-Za-z0-9_.-]{3,100}\.session_token',upstream or ''):raise Closed()
  self.base,self.origin,self.owner,self.upstream,self.call,self.clock=base,origin,owner,upstream,call,clock
  if type(owner_email) is not str or not 3<=len(owner_email)<=254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',owner_email):raise Closed()
  self.owner_email=owner_email.casefold()
  self.issuer='https://'+u.hostname
 def request(self,path,method='GET',data=None,cookie=None):
  headers={'Origin':self.origin,'Accept':'application/json'}
  if data is not None:headers['Content-Type']='application/json'
  if cookie:headers['Cookie']=self.upstream+'='+cookie
  return self.call(self.base+path,method,headers,None if data is None else json.dumps(data,separators=(',',':')).encode())
 def verify_jwt(self,token):
  if type(token) is not str or not 50<=len(token)<=8192:raise Closed()
  h,p,s=token.split('.');header=read_json(b64(h));payload=read_json(b64(p));sig=b64(s)
  if set(header)-{'alg','kid','typ'} or header.get('alg')!='EdDSA' or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',header.get('kid','')) or header.get('typ','JWT')!='JWT' or len(sig)!=64:raise Closed()
  now=int(self.clock());iat=payload.get('iat');exp=payload.get('exp')
  if payload.get('sub')!=self.owner or payload.get('role')!='authenticated' or payload.get('iss')!=self.issuer or payload.get('aud') not in (self.issuer,[self.issuer]) or type(iat)is not int or type(exp)is not int or not now-960<=iat<=now+5 or not now<exp<=iat+960 or ('nbf'in payload and (type(payload['nbf']) is not int or payload['nbf']>now)):raise Closed()
  status,headers,raw=self.request('/.well-known/jwks.json')
  if status!=200:raise Closed()
  keys=read_json(raw).get('keys',[]);matches=[j for j in keys if j.get('kid')==header['kid']]
  if not 1<=len(keys)<=16 or len(matches)!=1:raise Closed()
  j=matches[0]
  if j.get('kty')!='OKP' or j.get('crv')!='Ed25519' or 'd'in j or j.get('alg','EdDSA')!='EdDSA' or j.get('use','sig')!='sig':raise Closed()
  Ed25519PublicKey.from_public_bytes(b64(j['x'])).verify(sig,(h+'.'+p).encode())
 def current(self,cookie):
  try:
   if not cookie or not COOKIE_RE.fullmatch(cookie):return False
   status,h,raw=self.request('/get-session?disableCookieCache=true',cookie=cookie)
   if status!=200:return False
   x=read_json(raw);u=x['user'];s=x['session']
   from datetime import datetime
   expiry=datetime.fromisoformat(s['expiresAt'].replace('Z','+00:00')).timestamp()
   if u.get('id')!=self.owner or not isinstance(u.get('email'),str) or u['email'].casefold()!=self.owner_email or u.get('emailVerified') is not True or u.get('banned') is True or u.get('isAnonymous') is True or s.get('userId')!=self.owner or type(s.get('id')) is not str or not s['id'] or expiry<=self.clock():return False
   self.verify_jwt(pick(h,'set-auth-jwt'));return True
  except Exception:return False
 def login(self,email,password):
  if type(email) is not str or email.casefold()!=self.owner_email:return None
  s,h,raw=self.request('/sign-in/email','POST',{'email':email,'password':password,'rememberMe':False})
  if s!=200:return None
  m=[v.split(';')[0].split('=',1)[1] for v in h.get('set-cookie',[]) if v.startswith(self.upstream+'=')]
  if len(m)!=1 or not COOKIE_RE.fullmatch(m[0]):return None
  if not self.current(m[0]):
   try:self.request('/sign-out','POST',{},cookie=m[0])
   except Exception:pass
   return None
  return m[0]
 def logout(self,c):
  if not self.current(c):return False
  status,h,raw=self.request('/sign-out','POST',{},cookie=c)
  if status!=200 or read_json(raw).get('success') is not True:return False
  status,h,raw=self.request('/get-session?disableCookieCache=true',cookie=c)
  return status==401 or status==200 and read_json(raw) is None

 def signin_code_request(self,email):
  """Explicit owner-only passwordless sign-in request; provider signup stays disabled."""
  if type(email) is not str or email.casefold()!=self.owner_email:return False
  status,h,raw=self.request('/email-otp/send-verification-otp','POST',{'email':self.owner_email,'type':'sign-in'})
  try:return status==200 and read_json(raw).get('success') is True
  except Exception:return False
 def signin_code_confirm(self,email,otp):
  if type(email) is not str or email.casefold()!=self.owner_email or type(otp) is not str or not re.fullmatch(r'[0-9]{6}',otp):return None
  status,h,raw=self.request('/sign-in/email-otp','POST',{'email':self.owner_email,'otp':otp})
  if status!=200:return None
  cookies=[v.split(';')[0].split('=',1)[1] for v in h.get('set-cookie',[]) if v.startswith(self.upstream+'=')]
  if len(cookies)!=1 or not COOKIE_RE.fullmatch(cookies[0]):return None
  c=cookies[0]
  if not self.current(c):
   try:self.request('/sign-out','POST',{},cookie=c)
   except Exception:pass
   return None
  return c

class VerificationOwner(ManagedOwner):
 """Identity-only commissioning additionally permits explicit verification/reset; no signup."""
 def verification(self,email,otp=None):
  if type(email) is not str or email.casefold()!=self.owner_email:return False
  if otp is None:
   status,h,raw=self.request('/email-otp/send-verification-otp','POST',{'email':self.owner_email,'type':'email-verification'})
   try:return status==200 and read_json(raw).get('success') is True
   except Exception:return False
  if type(otp) is not str or not re.fullmatch(r'[0-9]{6}',otp):return False
  status,h,raw=self.request('/email-otp/verify-email','POST',{'email':self.owner_email,'otp':otp})
  # Ignore upstream response tokens and cookies. Email verification is not sign-in.
  try:
   d=read_json(raw)
   return status==200 and isinstance(d,dict) and not d.get('error') and (d.get('status') is True or d.get('success') is True)
  except Exception:return False

 def password_reset(self,email,otp=None,password=None):
  """Explicit existing-owner reset only. Never return provider tokens or cookies."""
  if type(email) is not str or email.casefold()!=self.owner_email:return False
  if otp is None and password is None:
   path='/email-otp/request-password-reset';data={'email':self.owner_email}
  elif type(otp) is str and re.fullmatch(r'[0-9]{6}',otp) and type(password) is str and 12<=len(password)<=128 and not any(ord(c)<32 for c in password):
   path='/email-otp/reset-password';data={'email':self.owner_email,'otp':otp,'password':password}
  else:return False
  status,h,raw=self.request(path,'POST',data)
  try:
   d=read_json(raw)
   return status==200 and isinstance(d,dict) and not d.get('error') and (d.get('status') is True or d.get('success') is True)
  except Exception:return False

