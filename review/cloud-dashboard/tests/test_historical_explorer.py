import unittest,datetime,hashlib
from test_cloud import DB,H,SOURCE_PROJECT
from p34.backend import Portfolio,Closed
P='b'*64;M='c'*64;A='d'*64;I='e'*64;T=datetime.datetime(2026,1,1,tzinfo=datetime.timezone.utc);CID='00000000-0000-0000-0000-000000000001'
class ExplorerDB(DB):
 def __init__(self):
  super().__init__();self.bound=True;self.foreign=False
 def execute(self,s,p=()):
  if not any(x in s for x in ('p34_intelligence.','p34_attachment_review.','p34_increment.','SELECT conversation_id FROM p34.conversations')):return super().execute(s,p)
  self.calls.append((s,p));self.rows=[]
  if 'v_manifest' in s:self.rows=[(SOURCE_PROJECT,H,M,'p34-typed-v1',T,P)] if self.bound else []
  elif 'v_edges' in s:self.rows=[('P26' if self.foreign else 'P32','conv1','CONVERSATION','Fictional conversation','P32','node1','EVIDENCE','Fictional source','HAS_EVIDENCE','e1',CID,'node2',H,T)]
  elif 'reader_summary' in s:self.rows=[(3,4,5,1,2,1,1)] if self.bound else []
  elif 'SELECT conversation_id FROM p34.conversations' in s:self.rows=[(CID,)] if p==(CID,) else []
  elif 'reader_conversation_page' in s:self.rows=[('1'*64,'EXACT_LOCATOR','PDF',42),('2'*64,'UNRESOLVED',None,None)] if not self.foreign else [('2'*64,'UNRESOLVED','PDF',42)]
  elif 'reader_metadata_summary' in s:self.rows=[(1,2,3,1)] if self.bound else []
  elif 'reader_metadata_page' in s:self.rows=[('m1','1'*64,'user',100,'CONNECTOR_VISIBLE_TEXT',False,9),('m2','2'*64,'assistant',200,'CONNECTOR_VISIBLE_TEXT',True,4)] if not self.foreign else [('m1','1'*64,'user',100,'ORIGINAL_BODY',False,9)]
class Tests(unittest.TestCase):
 def make(self,bound=True):
  d=ExplorerDB();return d,Portfolio(lambda:d,H,2,SOURCE_PROJECT,M,P if bound else None,A if bound else None,I if bound else None)
 def test_defaults_no_new_schema(self):
  d,p=self.make(False)
  for op,args in [('typed_graph',{'project_id':'P32','offset':0}),('attachment_summary',{}),('increment_summary',{})]:self.assertTrue(p.read(op,args)['status'].endswith('_NOT_BOUND'))
  self.assertFalse(any('p34_intelligence.' in s or 'p34_increment.' in s or 'p34_attachment_review.' in s for s,_ in d.calls))
 def test_typed_local_scope(self):
  d,p=self.make();a=p.read('typed_graph',{'project_id':'P32','offset':0});self.assertFalse(a['execution_authorized']);self.assertEqual(a['items'][0]['edge_kind'],'HAS_EVIDENCE');self.assertNotIn('body_text',a['items'][0]);d.foreign=True
  with self.assertRaises(Closed):p.read('typed_graph',{'project_id':'P32','offset':0})
 def test_attachment_exact_conv_no_raw_file(self):
  d,p=self.make();a=p.read('attachment_summary',{});self.assertEqual(a['counts']['unresolved_refs'],1)
  a=p.read('attachment_page',{'conversation_id':CID,'after_sha':None});self.assertEqual(a['items'][1]['link_state'],'UNRESOLVED');self.assertIsNone(a['items'][1]['bytes'])
  self.assertEqual(d.calls[-1][1],(A,hashlib.sha256(CID.encode()).hexdigest(),None,21));self.assertNotIn('locator',a['items'][0]);self.assertEqual(p.read('attachment_page',{'conversation_id':'foreign','after_sha':None})['status'],'NO_ATTACHMENT_METADATA')
  d.foreign=True
  with self.assertRaises(Closed):p.read('attachment_page',{'conversation_id':CID,'after_sha':None})
 def test_metadata_only_increment(self):
  d,p=self.make();a=p.read('increment_summary',{});self.assertEqual(a['counts']['truncated_versions'],1);self.assertEqual(a['v2_reader_status'],'NOT_BOUND')
  a=p.read('increment_page',{'conversation_id':CID,'after_message':None,'after_version':None});self.assertTrue(a['items'][1]['connector_truncated']);self.assertNotIn('body_text',a['items'][1]);self.assertNotIn('body_sha256',a['items'][1]);d.foreign=True
  with self.assertRaises(Closed):p.read('increment_page',{'conversation_id':CID,'after_message':None,'after_version':None})
 def test_role_and_argument_denials(self):
  d,p=self.make();d.role='owner'
  with self.assertRaises(Closed):p.read('attachment_summary',{})
  d.role='p34_dashboard_reader'
  for op,args in [('attachment_page',{'conversation_id':CID,'after_sha':None,'locator':'bad'}),('increment_page',{'conversation_id':'foreign','after_message':None,'after_version':None}),('increment_page',{'conversation_id':CID,'after_message':'m1','after_version':None}),('typed_graph',{'project_id':'P99','offset':0}),('attachment_download',{})]:
   with self.assertRaises(Closed):p.read(op,args)
  d.bound=False;self.assertEqual(p.read('attachment_summary',{})['status'],'ATTACHMENT_METADATA_NOT_BOUND')
  with self.assertRaises(Closed):p.read('typed_graph',{'project_id':'P32','offset':0})
if __name__=='__main__':unittest.main()
