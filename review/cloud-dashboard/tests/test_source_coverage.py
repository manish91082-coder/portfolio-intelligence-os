import unittest,json
from test_cloud import DB,Fixture,H,SOURCE_PROJECT,COOKIE,C,O
from p34.backend import Portfolio,Closed
from p34.http import handler
M='b'*64
class CoverageDB(DB):
 def __init__(self):
  super().__init__();self.bad=None
 def execute(self,s,p=()):
  if 'p34_project_evidence.manifest' in s:
   self.calls.append((s,p));self.rows=[('c'*64 if self.bad=='pin' else M,H,SOURCE_PROJECT)];return
  if s.startswith('SELECT project_id FROM p34.project_registry ORDER BY'):
   self.calls.append((s,p));self.rows=[('P00',),('P01',),('P02',)];return
  if s=='SELECT count(*) FROM p34.conversations':
   self.calls.append((s,p));self.rows=[(5,)];return
  if 'approved_mapping_counts' in s:
   self.calls.append((s,p));self.rows=[('P01',3),('P02',1)];return
  if s.startswith('WITH candidates AS MATERIALIZED'):
   self.calls.append((s,p));self.rows=[('P01',2,3,2,1,1,2),('P02',1,1,1,1,1,1),(None,3,4,2,2,1,3)]
   if self.bad=='foreign':self.rows[0]=('P35',2,3,2,1,1,2)
   if self.bad=='unassigned':self.rows[0]=('P00',2,3,2,1,1,2)
   if self.bad=='overlimit':self.rows[-1]=(None,501,501,2,2,1,501)
   if self.bad=='inconsistent':self.rows[-1]=(None,3,4,2,3,1,3)
   if self.bad=='duplicate':self.rows[-1]=(None,3,4,2,2,1,2)
   if self.bad=='database':raise RuntimeError('PRIVATE SENTINEL')
   return
  return super().execute(s,p)
class Tests(unittest.TestCase):
 def make(self,bound=True):
  d=CoverageDB();return d,Portfolio(lambda:d,H,4,SOURCE_PROJECT,M if bound else None)
 def test_unknown_without_exact_mapping(self):
  d,p=self.make(False);v=p.read('source_coverage',{});self.assertEqual(v['status'],'SOURCE_COVERAGE_NOT_BOUND');self.assertIsNone(v['totals']);self.assertFalse(any('p34_project_evidence' in s for s,_ in d.calls))
 def test_aggregate_scope_counts(self):
  d,p=self.make();v=p.read('source_coverage',{});z=v['totals'];self.assertEqual(z['approved_mapping_pairs'],4);self.assertEqual(z['source_conversations'],2);self.assertEqual(z['hash_verified_conversations'],1);self.assertEqual(z['hash_verified_project_nodes'],2);self.assertEqual(z['projects_with_hash_verified_sources'],2);self.assertEqual(z['archive_conversations'],5);self.assertEqual(v['items'][0]['approved_mapping_pairs'],0)
  self.assertFalse(v['execution_authorized']);self.assertNotIn('unassigned',z);self.assertTrue(all('conversation_id' not in x and 'body_text' not in x for x in v['items']))
  sql=next(s for s,_ in d.calls if s.startswith('WITH candidates AS MATERIALIZED'))
  self.assertIn('LIMIT 501',sql);self.assertIn('octet_length(n.body_text)<=1048576',sql);self.assertIn("sha256(convert_to(n.body_text,'UTF8'))",sql)
  self.assertIn(("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY",()),d.calls)
 def test_invalid_never_partial(self):
  for bad in ('pin','foreign','unassigned','overlimit','inconsistent','duplicate','database'):
   d,p=self.make();d.bad=bad
   with self.assertRaises(Closed,msg=bad):p.read('source_coverage',{})
  d,p=self.make()
  for args in ({'project_id':'P01'},{'q':'anything'},{'limit':1000},{'mapping_manifest_sha256':M}):
   with self.assertRaises(Closed):p.read('source_coverage',args)
 def test_owner_gate(self):
  d,p=self.make();f=Fixture();headers={'origin':O,'host':O[8:],'content-type':'application/json'};raw=json.dumps({'action':'read','operation':'source_coverage','args':{}}).encode()
  self.assertEqual(handler('POST','/api/portfolio',headers,raw,f.auth,p)[0],401);self.assertFalse(d.calls)
  f.active=True;headers['cookie']=COOKIE+'='+C;self.assertEqual(handler('POST','/api/portfolio',headers,raw,f.auth,p)[0],200)
  d.bad='database';r=handler('POST','/api/portfolio',headers,raw,f.auth,p);self.assertEqual(r[0],503);self.assertEqual(json.loads(r[2]),{'status':'PRIVATE_RUNTIME_CLOSED'})
  f.verified=False;self.assertEqual(handler('POST','/api/portfolio',headers,raw,f.auth,p)[0],401);d.role='portfolio_owner'
  with self.assertRaises(Closed):p.read('source_coverage',{})
if __name__=='__main__':unittest.main()
