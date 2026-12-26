import unittest,datetime,json
from test_cloud import DB,Fixture,H,SOURCE_PROJECT,C,COOKIE,O
from p34.backend import Portfolio,Closed
from p34.http import handler
PINS=(1,'1'*64,'2'*64,'3'*64)
STAMP=datetime.datetime(2026,1,1,tzinfo=datetime.timezone.utc)
COHORT='INDEX_WORKSTREAM_CANDIDATE'
class OverlayDB(DB):
 def __init__(self):
  super().__init__();self.bad=None;self.summary_calls=0
 def execute(self,sql,p=()):
  if 'p34_registry_overlay_review.' not in sql:return super().execute(sql,p)
  self.calls.append((sql,p))
  if 'reader_summary' in sql:
   assert p==PINS;self.summary_calls+=1;self.rows=[(1,STAMP,21,'INDEX_WORKSTREAM_CANDIDATE' if self.bad=='summary_cohort' else 'INDEX_ONLY_REVIEW',False,False,'1'*64,'4'*64 if self.bad=='wrong_pin' or (self.bad=='stale_after_page' and self.summary_calls>1) else '3'*64)]
   return
  assert 'reader_page' in sql and p[:5]==(*PINS,COHORT) and p[-1]==20
  after=p[-2];ns=list(range(2,22)) if after is None else [22] if after==21 else []
  if self.bad=='partial':ns=ns[:-1]
  if self.bad=='db_error':raise RuntimeError('PRIVATE SENTINEL')
  self.rows=[(f'W-{n}','Synthetic workstream','FOLDER_READY_BACKUP_PENDING',0,'NOT_TESTED','2026-01-01',n,f"'Project Index'!A{n}:L{n}",'a'*64,COHORT,False,False) for n in ns]
  if self.bad and self.rows:
   row=list(self.rows[0]);index,value={'active':(10,True),'assignment':(11,True),'project':(0,'P32'),'cohort':(9,'APPROVED'),'range':(7,'unrelated'), 'body':(1,'https://private.invalid/file'),'hash':(8,'invalid'),'row':(6,60),'email':(1,'user@example.test'),'control':(1,'A\x7fB'),'unicode':(1,'A\u202eB'),'token':(1,'A'*24),'credential':(1,'API Key'),'badid':(0,'A'*24),'credential_id':(0,'API-KEY'),'credential_plural':(1,'Tokens'),'date_bounds':(5,'1900-01-01'),'status':(2,'arbitrary status'),'restore':(4,'arbitrary restore'),'date':(5,'2026-02-30'),'bytes':(1,'A '+('x '*100)),'artifacts':(3,100001)}.get(self.bad,(0,row[0]));row[index]=value;self.rows[0]=tuple(row)
class Tests(unittest.TestCase):
 def make(self,bound=False):
  d=OverlayDB();return d,Portfolio(lambda:d,H,4,SOURCE_PROJECT,expected_workstream_overlay_pins=PINS if bound else None)
 def test_default_closed(self):
  d,p=self.make();v=p.read('overlay_workstreams',{});self.assertEqual(v['status'],'WORKSTREAM_OVERLAY_NOT_BOUND');self.assertIsNone(v['total_workstreams']);self.assertEqual(v['items'],[])
  self.assertFalse(any('p34_registry_overlay_review.' in s for s,_ in d.calls))
 def test_exact_projection_and_pagination(self):
  d,p=self.make(True);v=p.read('overlay_workstreams',{});self.assertEqual(len(v['items']),20);self.assertEqual(v['next_row'],21);self.assertEqual(v['total_workstreams'],21)
  self.assertEqual(v['rowset_sha'],PINS[3]);self.assertFalse(v['execution_authorized']);self.assertFalse(v['items'][0]['allows_conversation_assignment']);self.assertNotIn('body_text',v['items'][0]);self.assertNotIn('folder_id',v['items'][0])
  v=p.read('overlay_workstreams',{'after_row':21});self.assertEqual(len(v['items']),1);self.assertEqual(v['items'][0]['source_row'],22);self.assertIsNone(v['next_row'])
 def test_wrong_pins_or_payload_denied(self):
  d,p=self.make(True)
  for bad in ('wrong_pin','summary_cohort','active','assignment','project','cohort','range','body','hash','row','email','control','unicode','token','credential','badid','credential_id','credential_plural','date_bounds','status','restore','date','bytes','artifacts','partial','db_error'):
   d.bad=bad
   with self.assertRaises(Closed,msg=bad):p.read('overlay_workstreams',{})
  for args in ({'snapshot_sha':H},{'project_id':'P32'},{'cohort':'*'},{'after_row':True},{'after_row':-1},{'after_row':60},{'after_row':2,'limit':999}):
   with self.assertRaises(Closed):p.read('overlay_workstreams',args)
  for pins in ((1,H,H),[1,H,H,H],(True,H,H,H),(1,H,H,'bad')):
   with self.assertRaises(Closed):Portfolio(lambda:d,H,4,SOURCE_PROJECT,expected_workstream_overlay_pins=pins)
 def test_read_committed_and_stale_no_partial(self):
  d,p=self.make(True);d.bad='stale_after_page'
  with self.assertRaises(Closed):p.read('overlay_workstreams',{})
  self.assertEqual(d.summary_calls,2)
  self.assertIn(("SET TRANSACTION ISOLATION LEVEL READ COMMITTED, READ ONLY",()),d.calls)
  self.assertIn(("SET LOCAL idle_in_transaction_session_timeout='3000ms'",()),d.calls)
  self.assertIn(("SET LOCAL lock_timeout='1000ms'",()),d.calls)
  f=Fixture();f.active=True;d.bad='db_error'
  h={'origin':O,'host':O[8:],'cookie':COOKIE+'='+C,'content-type':'application/json'}
  result=handler('POST','/api/portfolio',h,json.dumps({'action':'read','operation':'overlay_workstreams','args':{}}).encode(),f.auth,p)
  self.assertEqual(result[0],503);self.assertEqual(json.loads(result[2]),{'status':'PRIVATE_RUNTIME_CLOSED'});self.assertNotIn(b'PRIVATE SENTINEL',result[2])
 def test_auth_scope(self):
  d,p=self.make(True);f=Fixture();h={'origin':O,'host':O[8:],'content-type':'application/json'};raw=json.dumps({'action':'read','operation':'overlay_workstreams','args':{}}).encode()
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],401);self.assertFalse(d.calls)
  f.active=True;h['cookie']=COOKIE+'='+C
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],200)
  f.verified=False
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],401)
  d.role='portfolio_owner'
  with self.assertRaises(Closed):p.read('overlay_workstreams',{})
if __name__=='__main__':unittest.main()
