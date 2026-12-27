import unittest, json, time, hashlib, base64
from datetime import datetime, timezone, timedelta
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from p34.auth import ManagedOwner,COOKIE
from p34.backend import Portfolio, Closed
from p34.http import handler
U='11111111-2222-4333-8444-555555555555'; E='owner@example.test'; H='a'*64; SOURCE_PROJECT='synthetic-project-12345678'; O='https://synthetic-p34.vercel.app'; B='https://ep-test.neonauth.us-east-2.aws.neon.tech/portfolio/auth'; HOST=B.split('/portfolio')[0]; C='synthetic_session_123456789'; UP='test.session_token'
def b64(b):return base64.urlsafe_b64encode(b).rstrip(b'=').decode()
class Fixture:
 def __init__(self):
  self.key=Ed25519PrivateKey.generate();self.active=False;self.calls=[];self.user=U;self.verified=True;self.foreignjwt=False;self.revocation=True;self.tamper=False
  self.auth=ManagedOwner(B,O,U,UP,E,self.call)
 def token(self):
  now=int(time.time());p=b64(json.dumps({'alg':'EdDSA','kid':'k'}).encode())+'.'+b64(json.dumps({'sub':'foreign' if self.foreignjwt else self.user,'role':'authenticated','iss':HOST,'aud':HOST,'iat':now,'exp':now+60}).encode());return p+'.'+b64((b'x'*64) if self.tamper else self.key.sign(p.encode()))
 def call(self,url,method,headers,body):
  self.calls.append((url,method));assert url.startswith(B+'/')
  def result(v,h=None,status=200):return status,h or {},json.dumps(v).encode()
  if url.endswith('/sign-in/email'):
   assert json.loads(body)['email']==E;self.active=True;return result({}, {'set-cookie':[UP+'='+C+'; Secure']})
  if url.endswith('/.well-known/jwks.json'):
   return result({'keys':[{'kid':'k','alg':'EdDSA','kty':'OKP','crv':'Ed25519','x':b64(self.key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))}]})
  if url.endswith('/get-session?disableCookieCache=true'):
   if not self.active:return result(None)
   assert headers['Cookie']==UP+'='+C;return result({'user':{'id':self.user,'email':E,'emailVerified':self.verified},'session':{'userId':self.user,'id':'managed-session','expiresAt':(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat()}},{'set-auth-jwt':[self.token()]})
  if url.endswith('/sign-out'):
   if self.revocation:self.active=False
   return result({'success':True})
  raise AssertionError('unexpected URL')
class DB:
 def __init__(self):self.calls=[];self.role='p34_dashboard_reader';self.source=H;self.source_project=SOURCE_PROJECT;self.body='Synthetic evidence';self.mismatch=False
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def cursor(self):return self
 def execute(self,sql,p=()):
  self.calls.append((sql,p));self.rows=[]
  if sql.startswith('SELECT current_user'):self.rows=[(self.role,'on')]
  elif sql.startswith('SELECT current_database'):self.rows=[('portfolio',False,False,False,False,False,False)]
  elif 'runtime_identity' in sql:self.rows=[(self.source_project,self.source)]
  elif 'WITH page AS MATERIALIZED' in sql:self.rows=[('c','n','user',H,'Synthetic title','Synthetic excerpt',2,2,1,'c','z')]
  elif 'count(*)' in sql:self.rows=[(2,1,1,1)]
  elif 'project_registry' in sql:self.rows=[('P34',{'name':'Synthetic Project','status':'PARTIAL','secret':'not projected'})]
  elif 'AS body_text,n.body_sha256' in sql:self.rows=[('c','n','user',self.body,'a'*64 if self.mismatch else hashlib.sha256(self.body.encode()).hexdigest(),'Synthetic title')]
  elif 'left(coalesce' in sql:self.rows=[('c','n','user',H,'Synthetic title','Synthetic excerpt')]
  elif 'FROM p34.conversations' in sql:self.rows=[('c','Synthetic title')]
 def fetchone(self):return self.rows[0]
 def fetchall(self):return self.rows
class Tests(unittest.TestCase):
 def setup(self):
  f=Fixture();db=DB();return f,db,Portfolio(lambda:db,H,4,SOURCE_PROJECT)
 def req(self,f,p,b,*,cookie=None,origin=O,method='POST',path='/api/portfolio'):
  h={'origin':origin,'host':O[8:],'content-type':'application/json'}
  if cookie:h['cookie']=COOKIE+'='+cookie
  return handler(method,path,h,json.dumps(b).encode(),f.auth,p)
 def test_anonymous_and_wrong_origin(self):
  f,db,p=self.setup()
  self.assertEqual(self.req(f,p,{'action':'read','operation':'summary','args':{}})[0],401)
  self.assertEqual(self.req(f,p,{'action':'login','email':E,'password':'test'},origin='https://wrong.invalid')[0],403)
  self.assertEqual(self.req(f,p,{'action':'login','email':'foreign@example.test','password':'test'})[0],401)
  self.assertFalse(f.calls);self.assertFalse(db.calls)
 def test_managed_login_read_and_logout(self):
  f,db,p=self.setup();r=self.req(f,p,{'action':'login','email':E,'password':'test'});self.assertEqual(r[0],200);self.assertIn('HttpOnly',r[1]['Set-Cookie']);self.assertNotIn(C.encode(),r[2])
  r=self.req(f,p,{'action':'read','operation':'summary','args':{}},cookie=C);d=json.loads(r[2]);self.assertEqual(d['messages'],2);self.assertFalse(d['migration_verified_complete']);self.assertEqual(d['remaining_estimate'],2)
  r=self.req(f,p,{'action':'logout'},cookie=C);self.assertEqual(r[0],200);self.assertIn('Max-Age=0',r[1]['Set-Cookie']);self.assertEqual(self.req(f,p,{'action':'session'},cookie=C)[0],401)
 def test_foreign_unverified_tampered(self):
  for k,v in [('verified',False),('foreignjwt',True),('tamper',True),('user','foreign')]:
   f,db,p=self.setup();setattr(f,k,v);self.assertEqual(self.req(f,p,{'action':'login','email':E,'password':'test'})[0],401);self.assertFalse(db.calls)
 def test_project_scope_and_injection_parameter(self):
  f,db,p=self.setup();f.active=True
  r=self.req(f,p,{'action':'read','operation':'projects','args':{}},cookie=C);self.assertNotIn(b'secret',r[2]);self.assertEqual(r[0],200)
  q="abc' OR 1=1";self.assertEqual(self.req(f,p,{'action':'read','operation':'search','args':{'q':q}},cookie=C)[0],200);self.assertEqual(db.calls[-1][1],(q,q));self.assertNotIn(q,db.calls[-1][0])
  self.assertEqual(self.req(f,p,{'action':'read','operation':'delete','args':{}},cookie=C)[0],503)
 def test_role_and_source_mismatch(self):
  for k,v in [('role','owner'),('source','b'*64),('source_project','foreign-project-12345678')]:
   f,db,p=self.setup();f.active=True;setattr(db,k,v);self.assertEqual(self.req(f,p,{'action':'read','operation':'summary','args':{}},cookie=C)[0],503)
 def test_evidence_hash_mismatch(self):
  f,db,p=self.setup();f.active=True;args={'conversation_id':'c','node_id':'n'}
  self.assertTrue(json.loads(self.req(f,p,{'action':'read','operation':'evidence','args':args},cookie=C)[2])['hash_verified']);db.mismatch=True;d=json.loads(self.req(f,p,{'action':'read','operation':'evidence','args':args},cookie=C)[2]);self.assertFalse(d['hash_verified']);self.assertNotIn('body_text',d)
 def test_unknown_logout_not_success(self):
  f,db,p=self.setup();f.active=True;f.revocation=False;r=self.req(f,p,{'action':'logout'},cookie=C);self.assertEqual(r[0],503);self.assertEqual(json.loads(r[2])['status'],'LOGOUT_NOT_CONFIRMED')
 def test_unbound_project_evidence_no_new_queries(self):
  f,db,p=self.setup();f.active=True
  d=json.loads(self.req(f,p,{'action':'read','operation':'project_evidence_search','args':{'project_id':'P01','q':'synthetic','offset':0}},cookie=C)[2]);self.assertEqual(d['status'],'PROJECT_EVIDENCE_NOT_BOUND');self.assertFalse(any('p34_project_evidence' in sql for sql,_ in db.calls))
  for args in ({'project_id':'P99','q':'synthetic','offset':0},{'project_id':'P01','q':'synthetic','offset':-1},{'project_id':'P01','q':'synthetic','offset':0,'auto_route':True}):self.assertEqual(self.req(f,p,{'action':'read','operation':'project_evidence_search','args':args},cookie=C)[0],503)
 def test_literal_keyset_coverage_and_count_target_separate(self):
  f,db,p=self.setup();f.active=True
  d=json.loads(self.req(f,p,{'action':'read','operation':'search','args':{'q':'हिंदी'}},cookie=C)[2]);self.assertEqual(d['scanned_nodes'],2);self.assertTrue(d['search_coverage_complete']);self.assertEqual(d['search_method'],'CASE_INSENSITIVE_LITERAL_BODY_OR_TITLE_KEYSET')
  self.assertEqual(db.calls[-1][1],('हिंदी','हिंदी'))
  req={'action':'read','operation':'search','args':{'q':'ERP','cursor':{'conversation_id':'c','node_id':'n'}}};self.assertEqual(self.req(f,p,req,cookie=C)[0],200);self.assertEqual(db.calls[-1][1],('c','n','ERP','ERP'))
  p=Portfolio(lambda:db,H,2,SOURCE_PROJECT);d=json.loads(self.req(f,p,{'action':'read','operation':'summary','args':{}},cookie=C)[2]);self.assertTrue(d['count_target_reached']);self.assertFalse(d['migration_verified_complete']);self.assertEqual(d['independent_reconciliation'],'NOT_BOUND_IN_RUNTIME')
 def test_no_execution_gates(self):
  f,db,p=self.setup();f.active=True;d=json.loads(self.req(f,p,{'action':'read','operation':'agents','args':{}},cookie=C)[2]);self.assertFalse(d['execution_authorized']);self.assertEqual(d['status'],'NOT_VERIFIED')
if __name__=='__main__':unittest.main()

class TimelineReadTests(unittest.TestCase):
 def test_fixed_timeline_route_and_legacy_unchanged(self):
  from p34.backend import check
  from p34.project_evidence import project_read
  good={'project_id':'P01','offset':0,'order':'conversation_updated_desc'}
  check('project_evidence_browse',good)
  for a in ({**good,'order':'other'},{**good,'order':None},{**good,'offset':1},{**good,'extra':True}):
   with self.assertRaises(Closed):check('project_evidence_browse',a)
  with self.assertRaises(Closed):check('project_evidence_search',{**good,'q':'x'})
  h=hashlib.sha256(b'Fixture timeline').hexdigest(); stamp=datetime(2026,1,2,4,5,6,123456,tzinfo=timezone(timedelta(hours=5,minutes=30))).timestamp(); calls=[]
  def rows(sql,params=()):
   calls.append((sql,params))
   if 'manifest WHERE' in sql:return [(H,H,SOURCE_PROJECT)]
   if 'approved_mapping_counts' in sql:return [(1,)]
   if 'count(*)' in sql:return [(1,1)]
   r=('P01','synthetic-c','synthetic-n','user',h,'APPROVED_PRIMARY',H,H,H,H,1,'Fixture title','Fixture timeline')
   return [r+(stamp,)] if 'c.updated_at' in sql else [r]
  d=project_read(rows,'project_evidence_browse',good,H,H,SOURCE_PROJECT); self.assertEqual(d['order'],good['order']); self.assertEqual(d['evidence'][0]['conversation_updated_at'],'2026-01-01T22:35:06.123456Z'); self.assertNotIn('body_text',d['evidence'][0]); self.assertIn('c.updated_at DESC NULLS LAST,v.conversation_id,v.node_id',calls[-1][0]); self.assertEqual(calls[-1][1],('P01',20,0))
  old=project_read(rows,'project_evidence_browse',{'project_id':'P01','offset':0},H,H,SOURCE_PROJECT); self.assertNotIn('order',old);self.assertNotIn('conversation_updated_at',old['evidence'][0]);self.assertNotIn('c.updated_at',calls[-1][0])
  stamp=None;d=project_read(rows,'project_evidence_browse',good,H,H,SOURCE_PROJECT);self.assertIsNone(d['evidence'][0]['conversation_updated_at'])
  for stamp in (1767306906123.456, float('nan'),float('inf'),float('-inf'),True,'1767306906',datetime(2026,1,1,tzinfo=timezone.utc),946684799.0,4102444800.0,10**400):
   with self.subTest(stamp=repr(stamp)):
    with self.assertRaises(Closed):project_read(rows,'project_evidence_browse',good,H,H,SOURCE_PROJECT)
    self.assertNotIn('order',project_read(rows,'project_evidence_browse',{'project_id':'P01','offset':0},H,H,SOURCE_PROJECT))
