"""All data requests POST, exact same-origin, current managed owner required."""
import os,json,re
from .auth import ManagedOwner,VerificationOwner,cookie_value,set_cookie,CLEAR,read_json
from .backend import Portfolio,postgres_connector,Closed,exact,string
from .binding_pins import DATA_PIN_KEYS,review_pins,review_connection,dormant_reader_pins,CONTROL_CENTER_PIN
HEADERS={'Cache-Control':'private, no-store','Content-Type':'application/json; charset=utf-8','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'; base-uri 'none'"}
def respond(status,data,cookie=None):return status,{**HEADERS,**({'Set-Cookie':cookie} if cookie else {})},json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
def handler(method,path,headers,raw,auth,portfolio):
 try:
  if method!='POST' or path!='/api/portfolio' or headers.get('origin')!=auth.origin or headers.get('host')!=auth.origin[8:] or headers.get('sec-fetch-site')=='cross-site' or headers.get('authorization') or headers.get('content-encoding'):return respond(403,{'status':'DENIED'})
  if headers.get('content-type','').split(';')[0].strip().lower()!='application/json' or not 0<len(raw)<=8192:return respond(400,{'status':'INVALID'})
  b=read_json(raw);c=cookie_value(headers.get('cookie',''))
  commissioning=isinstance(auth,VerificationOwner)
  if commissioning and exact(b,['action']) and b['action']=='commissioning-mode':
   return respond(200,{'status':'OWNER_VERIFICATION_ONLY'})
  if commissioning and exact(b,['action','email']) and b['action']=='verification-send':
   if c or not string(b['email'],254):return respond(400,{'status':'INVALID'})
   return respond(200,{'status':'CODE_REQUEST_ACCEPTED'}) if auth.verification(b['email']) else respond(401,{'status':'DENIED'})
  if commissioning and exact(b,['action','email','otp']) and b['action']=='verification-confirm':
   if c or not string(b['email'],254) or not isinstance(b['otp'],str) or not re.fullmatch(r'[0-9]{6}',b['otp']):return respond(400,{'status':'INVALID'})
   return respond(200,{'status':'VERIFICATION_SUBMITTED_SIGN_IN'}) if auth.verification(b['email'],b['otp']) else respond(401,{'status':'DENIED'})
  if commissioning and exact(b,['action','email']) and b['action']=='password-reset-send':
   if c or not string(b['email'],254):return respond(400,{'status':'INVALID'})
   return respond(200,{'status':'RESET_CODE_REQUEST_ACCEPTED'}) if auth.password_reset(b['email']) else respond(401,{'status':'DENIED'})
  if commissioning and exact(b,['action','email','otp','password']) and b['action']=='password-reset-confirm':
   if c or not string(b['email'],254) or not isinstance(b['otp'],str) or not re.fullmatch(r'[0-9]{6}',b['otp']) or not string(b['password'],128) or len(b['password'])<12:return respond(400,{'status':'INVALID'})
   return respond(200,{'status':'PASSWORD_RESET_SUBMITTED_SIGN_IN'}) if auth.password_reset(b['email'],b['otp'],b['password']) else respond(401,{'status':'DENIED'})
  if exact(b,['action','email']) and b['action']=='signin-code-send':
   if c or not string(b['email'],254):return respond(400,{'status':'INVALID'})
   return respond(200,{'status':'SIGNIN_CODE_REQUEST_ACCEPTED'}) if auth.signin_code_request(b['email']) else respond(401,{'status':'DENIED'})
  if exact(b,['action','email','otp']) and b['action']=='signin-code-confirm':
   if c or not string(b['email'],254) or not isinstance(b['otp'],str) or not re.fullmatch(r'[0-9]{6}',b['otp']):return respond(400,{'status':'INVALID'})
   v=auth.signin_code_confirm(b['email'],b['otp'])
   return respond(200,{'status':'AUTHENTICATED'},set_cookie(v)) if v else respond(401,{'status':'DENIED'})
  if commissioning and isinstance(b,dict) and b.get('action')=='read':return respond(403,{'status':'PRIVATE_DATA_NOT_BOUND'})
  if exact(b,['action','email','password']) and b['action']=='login':
   if not string(b['email'],254) or not string(b['password'],128) or c:return respond(400,{'status':'INVALID'})
   v=auth.login(b['email'],b['password']);return respond(200,{'status':'AUTHENTICATED'},set_cookie(v)) if v else respond(401,{'status':'DENIED'})
  if exact(b,['action']) and b['action']=='logout':
   ok=auth.logout(c) if c else False;return respond(200 if ok else 503,{'status':'SIGNED_OUT' if ok else 'LOGOUT_NOT_CONFIRMED'},CLEAR)
  if not auth.current(c):return respond(401,{'status':'AUTHENTICATION_REQUIRED'},CLEAR if c else None)
  if exact(b,['action']) and b['action']=='session':return respond(200,{'status':'AUTHENTICATED'})
  if exact(b,['action','operation','args']) and b['action']=='read':
   if not portfolio:return respond(503,{'status':'PRIVATE_DATA_NOT_BOUND'})
   result=portfolio.read(b['operation'],b['args'])
   if not auth.current(c):return respond(401,{'status':'AUTHENTICATION_REQUIRED'},CLEAR)
   return respond(200,result)
  return respond(400,{'status':'INVALID'})
 except Closed:return respond(503,{'status':'PRIVATE_RUNTIME_CLOSED'})
 except Exception:return respond(503,{'status':'PRIVATE_RUNTIME_CLOSED'})
def configured():
 if os.getenv('VERCEL')!='1' or not re.fullmatch(r'dpl_[A-Za-z0-9]+',os.getenv('VERCEL_DEPLOYMENT_ID','')) or not re.fullmatch(r'[a-z0-9-]+\.vercel\.app',os.getenv('VERCEL_URL','')) or not re.fullmatch(r'prj_[A-Za-z0-9]+',os.getenv('P34_EXPECTED_PROJECT_ID','')) or os.getenv('P34_RUNTIME_MODE') not in ('owner-test','owner-verification') or os.getenv('VERCEL_ENV')!='preview' or os.getenv('VERCEL_TARGET_ENV')!='preview' or os.getenv('VERCEL_PROJECT_ID')!=os.getenv('P34_EXPECTED_PROJECT_ID') or not os.getenv('P34_EXPECTED_PROJECT_ID') or not os.getenv('VERCEL_URL'):raise Closed()
 origin='https://'+os.environ['VERCEL_URL']
 mode=os.environ['P34_RUNTIME_MODE']
 # Only Render fixed server-only secret-file binding is reviewed; Vercel remains unbound.
 if CONTROL_CENTER_PIN in os.environ:raise Closed()
 if mode=='owner-verification' and any(k in os.environ for k in ('P34_READ_DSN','P34_SOURCE_SHA256','P34_TARGET_MESSAGES','P34_EXPECTED_SOURCE_PROJECT_ID',*DATA_PIN_KEYS)):raise Closed()
 mapping,projection,attachment=review_pins(os.environ)
 selected=None if mode=='owner-verification' else review_connection(os.environ,(mapping,projection,attachment))
 overlay,association=dormant_reader_pins(os.environ,mode,(mapping,projection,attachment),selected[1] if selected else None)
 auth=(VerificationOwner if mode=='owner-verification' else ManagedOwner)(os.environ['P34_AUTH_BASE'],origin,os.environ['P34_OWNER_USER_ID'],os.environ['P34_AUTH_COOKIE_NAME'],os.environ['P34_OWNER_EMAIL'])
 if mode=='owner-verification':return auth,None
 dsn,endpoint=selected
 portfolio=Portfolio(postgres_connector(dsn,expected_endpoint=endpoint),os.environ['P34_SOURCE_SHA256'],int(os.environ['P34_TARGET_MESSAGES']),os.environ['P34_EXPECTED_SOURCE_PROJECT_ID'],expected_mapping_sha=mapping,expected_review_projection_sha=projection,expected_attachment_snapshot_sha=attachment,expected_workstream_overlay_pins=overlay,expected_source_association_pins=association)
 return auth,portfolio
