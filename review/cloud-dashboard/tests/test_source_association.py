import unittest,json
from test_cloud import DB,Fixture,H,SOURCE_PROJECT,COOKIE,C,O
from p34.backend import Portfolio,Closed
from p34.http import handler
from p34.source_association import FIELDS
PINS=(1,'1'*64,'2'*64)
def item(n,flat=False):
 x=dict(candidate_id=f'{n:064x}',candidate_record_sha='3'*64,target_kind='DORMANT_INDEX_WORKSTREAM' if flat else 'ORIGINAL_CANONICAL_REGISTRY',target_id='W-FIXTURE' if flat else 'P01',source_mode='FLAT_VISIBLE' if flat else 'RAW_PAGE',capture_sha='4'*64,manifest_sha='5'*64,body_sha='6'*64,byte_size=12,evidence_rule='OVERLAY_FLAT_VISIBLE_DIRECTIVE' if flat else 'ORIGINAL_RAW_PAGE_DIRECTIVE',source_ordinal=0 if flat else None,source_file_sha='7'*64 if flat else None,page_no=None if flat else 1,fragment_ordinal=None if flat else 0,start_offset=None if flat else 0,end_offset=None if flat else 8,page_sha=None if flat else '8'*64,chunk_sha=None if flat else '9'*64,direct_naming_scope='CURRENT_OWNER_NAMED_CAPTURE_REVIEW_ONLY',historical_scope='EXACT_COMPLETE_USER_ROLE_PATTERN_REVIEW_ONLY',review_state='CANDIDATE',authority='NONE',active=False,allows_assignment=False)
 return x
class AssocDB(DB):
 def __init__(self):
  super().__init__();self.bad=None;self.summary_calls=0
 def execute(self,sql,p=()):
  if 'p34_source_association_review.' not in sql:return super().execute(sql,p)
  self.calls.append((sql,p))
  if 'reader_summary' in sql:
   assert p==PINS;self.summary_calls+=1;self.rows=[(1,21,'SOURCE_ASSOCIATION_REVIEW_ONLY','NONE',False,False,'1'*64,'0'*64 if self.bad=='stale' and self.summary_calls>1 or self.bad=='wrong_pin' else '2'*64)];return
  assert 'reader_page' in sql and p[:4]==(*PINS,'CANDIDATE') and p[-1]==20
  if self.bad=='db_error':raise RuntimeError('PRIVATE SENTINEL')
  ns=range(1,21) if p[-2] is None else [21] if p[-2]==f'{20:064x}' else []
  items=[item(n,n%2==0) for n in ns]
  if self.bad=='partial':items=items[:-1]
  if self.bad and items:
   changes={'scope':{'historical_scope':'FOREIGN'},'target':{'target_id':'W-FOREIGN'},'assignment':{'allows_assignment':True},'authority':{'authority':'APPROVED'},'active':{'active':True},'mode':{'source_mode':'FLAT_VISIBLE'},'rule':{'evidence_rule':'RAW NOTE'},'hash':{'candidate_record_sha':'bad'},'offset':{'end_offset':13},'rawfile':{'source_file_sha':'7'*64},'order':{'candidate_id':'f'*64},'credential':{'target_id':'SECRET'},'size':{'byte_size':1048577}}
   items[0].update(changes.get(self.bad,{}))
  self.rows=[tuple(x[k] for k in FIELDS) for x in items]
class Tests(unittest.TestCase):
 def make(self,bound=False):
  d=AssocDB();return d,Portfolio(lambda:d,H,4,SOURCE_PROJECT,expected_source_association_pins=PINS if bound else None)
 def test_default_closed(self):
  d,p=self.make();v=p.read('source_associations',{});self.assertEqual(v['status'],'SOURCE_ASSOCIATION_NOT_BOUND');self.assertIsNone(v['total_candidates']);self.assertFalse(v['allows_assignment']);self.assertFalse(any('p34_source_association_review.' in s for s,_ in d.calls))
 def test_pinned_projection_and_paging(self):
  d,p=self.make(True);v=p.read('source_associations',{});self.assertEqual(len(v['items']),20);self.assertEqual(v['next_candidate'],f'{20:064x}');self.assertFalse(v['execution_authorized']);self.assertEqual(v['items'][0]['evidence_rule'],'ORIGINAL_RAW_PAGE_DIRECTIVE');self.assertIsNone(v['items'][0]['source_file_sha']);self.assertIsNone(v['items'][1]['page_sha'])
  for x in v['items']:
   self.assertNotIn('body_text',x);self.assertNotIn('conversation_id',x);self.assertNotIn('message_id',x)
  self.assertEqual(d.summary_calls,2);self.assertIn(("SET TRANSACTION ISOLATION LEVEL READ COMMITTED, READ ONLY",()),d.calls)
  v=p.read('source_associations',{'after_candidate':f'{20:064x}'});self.assertEqual(len(v['items']),1);self.assertIsNone(v['next_candidate'])
 def test_reject_malformed_or_foreign(self):
  for bad in ('wrong_pin','stale','scope','target','assignment','authority','active','mode','rule','hash','offset','rawfile','order','credential','size','partial','db_error'):
   d,p=self.make(True);d.bad=bad
   with self.assertRaises(Closed,msg=bad):p.read('source_associations',{})
  d,p=self.make(True)
  for args in ({'project_id':'P01'},{'manifest_sha':H},{'after_candidate':'bad'},{'after_candidate':True},{'cohort':'*'}):
   with self.assertRaises(Closed):p.read('source_associations',args)
  for pins in ((1,H,H,H),(True,H,H),[1,H,H],(1,H,'bad')):
   with self.assertRaises(Closed):Portfolio(lambda:d,H,4,SOURCE_PROJECT,expected_source_association_pins=pins)
 def test_auth_and_sanitized_failure(self):
  d,p=self.make(True);f=Fixture();h={'origin':O,'host':O[8:],'content-type':'application/json'};raw=json.dumps({'action':'read','operation':'source_associations','args':{}}).encode()
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],401);self.assertFalse(d.calls)
  f.active=True;h['cookie']=COOKIE+'='+C
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],200)
  d.bad='db_error';r=handler('POST','/api/portfolio',h,raw,f.auth,p);self.assertEqual(r[0],503);self.assertEqual(json.loads(r[2]),{'status':'PRIVATE_RUNTIME_CLOSED'})
  f.verified=False;self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],401)
  d.role='portfolio_owner'
  with self.assertRaises(Closed):p.read('source_associations',{})
if __name__=='__main__':unittest.main()
