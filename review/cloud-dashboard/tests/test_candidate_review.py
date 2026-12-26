import unittest,json,datetime
from test_cloud import Fixture,DB,H,SOURCE_PROJECT,C,O
from p34.backend import Portfolio,Closed
from p34.http import handler
M='b'*64;P='c'*64;T=datetime.datetime(2026,1,1,tzinfo=datetime.timezone.utc)
def candidate(project='P32',kind='DECISION',cid='candidate-1',stamp=T):
 return (project,cid,kind,'Fictional historical candidate','CANDIDATE','evidence-1','conv','node',*(['d'*64]*5),1,5,'e'*64,'HISTORICAL_REPORT',stamp)
class CandidateDB(DB):
 def __init__(self):
  super().__init__();self.manifest=(SOURCE_PROJECT,H,M,'p34-typed-v1',T,P);self.candidates=[candidate()];self.bad_scope=False
 def execute(self,sql,p=()):
  if 'p34_intelligence.' not in sql:return super().execute(sql,p)
  self.calls.append((sql,p))
  if 'v_manifest' in sql:self.rows=[self.manifest] if self.manifest else []
  elif self.bad_scope:self.rows=[candidate('P26')]
  elif 'q.id=%s' in sql:self.rows=[r for r in self.candidates if (r[0],r[2],r[1])==p]
  else:self.rows=[r for r in self.candidates if (r[0],r[2])==p[:2]][p[3]:p[3]+p[2]]
class TestCandidateReview(unittest.TestCase):
 def setup(self,bound=True):
  f=Fixture();f.active=True;d=CandidateDB();p=Portfolio(lambda:d,H,2,SOURCE_PROJECT,M,P if bound else None);return f,d,p
 def req(self,f,p,op='candidate_review_list',args=None,cookie=C):
  h={'origin':O,'host':O[8:],'content-type':'application/json'}
  if cookie:h['cookie']='__Host-p34_session='+cookie
  return handler('POST','/api/portfolio',h,json.dumps({'action':'read','operation':op,'args':args if args is not None else {'project_id':'P32','kind':'DECISION','offset':0}}).encode(),f.auth,p)
 def test_default_unbound_no_intelligence_access(self):
  f,d,p=self.setup(False);r=self.req(f,p);self.assertEqual(r[0],200);self.assertEqual(json.loads(r[2])['status'],'CANDIDATE_REVIEW_NOT_BOUND')
  self.assertFalse(any('p34_intelligence.' in x[0] for x in d.calls))
  self.assertRaises(Closed,Portfolio,lambda:d,H,2,SOURCE_PROJECT,None,P)
 def test_exact_list_detail_no_execution_or_bodies(self):
  f,d,p=self.setup();r=self.req(f,p);self.assertEqual(r[0],200);a=json.loads(r[2]);self.assertEqual(a['status'],'HISTORICAL_CANDIDATES');self.assertEqual(len(a['items']),1)
  self.assertEqual(a['disposition'],'PENDING');self.assertEqual(a['current_status'],'UNKNOWN');self.assertFalse(a['approval_authorized']);self.assertFalse(a['execution_authorized'])
  item=a['items'][0];self.assertNotIn('body_text',item);self.assertEqual(item['observed_at'],T.isoformat());self.assertEqual(item['scope'],'historical_candidate')
  self.assertIn('REPEATABLE READ, READ ONLY',d.calls[0][0])
  q={'project_id':'P32','kind':'DECISION','candidate_id':'candidate-1'}
  r=self.req(f,p,'candidate_review_detail',q);self.assertEqual(json.loads(r[2])['items'][0]['candidate_id'],'candidate-1');self.assertEqual(d.calls[-1][1],('P32','DECISION','candidate-1'))
  self.assertNotIn('candidate-1',d.calls[-1][0])
 def test_foreign_empty_and_invalid(self):
  f,d,p=self.setup();q={'project_id':'P26','kind':'DECISION','candidate_id':'candidate-1'}
  self.assertEqual(json.loads(self.req(f,p,'candidate_review_detail',q)[2])['status'],'NO_HISTORICAL_CANDIDATE')
  d.bad_scope=True;self.assertEqual(self.req(f,p)[0],503)
  for args in [{'project_id':'P99','kind':'DECISION','offset':0},{'project_id':'P32','kind':'RESOURCE','offset':0},{'project_id':'P32','kind':'DECISION','offset':True},{'project_id':'P32','kind':'DECISION','offset':0,'authorize':True}]:self.assertEqual(self.req(f,p,args=args)[0],503)
  self.assertEqual(self.req(f,p,'candidate_review_approve',{'project_id':'P32'})[0],503)
 def test_identity_role_stale_revocation(self):
  f,d,p=self.setup();self.assertEqual(self.req(f,p,cookie=None)[0],401);self.assertFalse(d.calls)
  d.role='owner';self.assertEqual(self.req(f,p)[0],503);d.role='p34_dashboard_reader'
  for bad in [None,(SOURCE_PROJECT,H,M,'p34-typed-v1',T,'a'*64),(SOURCE_PROJECT,H,'a'*64,'p34-typed-v1',T,P),('foreign-project-12345678',H,M,'p34-typed-v1',T,P)]:
   d.manifest=bad;self.assertEqual(self.req(f,p)[0],503)
  d.manifest=(SOURCE_PROJECT,H,M,'p34-typed-v1',T,P);d.candidates=[candidate(stamp=T+datetime.timedelta(days=1))];self.assertEqual(self.req(f,p)[0],503)
  f.active=False;self.assertEqual(self.req(f,p)[0],401)
 def test_page_limit_and_duplicate(self):
  f,d,p=self.setup();d.candidates=[candidate(cid=f'candidate-{i}') for i in range(21)]
  a=json.loads(self.req(f,p)[2]);self.assertEqual(len(a['items']),20);self.assertTrue(a['has_more'])
  a=json.loads(self.req(f,p,args={'project_id':'P32','kind':'DECISION','offset':20})[2]);self.assertEqual(len(a['items']),1);self.assertFalse(a['has_more'])
  d.candidates=[candidate(),candidate()];self.assertEqual(self.req(f,p)[0],503)
if __name__=='__main__':unittest.main()
