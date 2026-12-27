import unittest,json
from test_cloud import DB,Fixture,H,SOURCE_PROJECT,COOKIE,C,O
from p34.backend import Portfolio,Closed
from p34.http import handler
class ConversationDB(DB):
 def __init__(self):
  super().__init__();self.bad=None;self.nodes={'c':[f'n{i:03d}' for i in range(205)],'foreign':['f1'],'empty':[]}
 def execute(self,sql,p=()):
  if sql.startswith('SELECT conversation_id FROM p34.conversations WHERE conversation_id='):
   self.calls.append((sql,p));self.rows=[(p[0],)] if p[0] in self.nodes else [];return
  if sql.startswith(('SELECT node_id FROM p34.messages WHERE conversation_id=','SELECT conversation_id,node_id FROM p34.messages WHERE conversation_id=')):
   self.calls.append((sql,p));cid,n=p;local=self.nodes[cid]
   if 'node_id=%s' in sql:self.rows=[(n,)] if n in local else [];return
   assert 'node_id<=%s ORDER BY node_id DESC LIMIT 101' in sql
   self.rows=[(cid,x) for x in reversed([x for x in local if x<=n])][:101]
   if self.bad=='previous':self.rows[-1]=('foreign',self.rows[-1][1])
   return
  if 'count(*) FILTER (WHERE node_id<=%s)' in sql:
   self.calls.append((sql,p));after,cid=p;local=self.nodes[cid];self.rows=[(len(local),sum(x<=after for x in local))];return
  if sql.startswith('SELECT count(*),0::bigint'):
   self.calls.append((sql,p));self.rows=[(len(self.nodes[p[0]])+(1 if self.bad=='count' else 0),0)];return
  if sql.startswith('SELECT n.conversation_id,n.node_id,n.author_role,n.body_sha256'):
   self.calls.append((sql,p));cid=p[0];after=p[1] if len(p)==2 else '';ns=[x for x in self.nodes[cid] if x>after][:101]
   assert 'ORDER BY n.node_id LIMIT 101' in sql
   self.rows=[(cid,x,'user','a'*64,'Synthetic conversation','Synthetic excerpt') for x in ns]
   if self.bad=='foreign':self.rows[0]=('foreign',*self.rows[0][1:])
   if self.bad=='duplicate':self.rows[1]=self.rows[0]
   if self.bad=='partial':self.rows=self.rows[:-1]
   if self.bad=='hash':self.rows[0]=(*self.rows[0][:3],'bad',*self.rows[0][4:])
   if self.bad=='database':raise RuntimeError('PRIVATE SENTINEL')
   return
  return super().execute(sql,p)
class Tests(unittest.TestCase):
 def make(self):
  d=ConversationDB();return d,Portfolio(lambda:d,H,4,SOURCE_PROJECT)
 def test_first_next_previous_exact(self):
  d,p=self.make();first=p.read('conversation',{'conversation_id':'c'})
  self.assertEqual(first['stored_nodes'],205);self.assertEqual((first['position_start'],first['position_end'],first['page_nodes']),(1,100,100));self.assertFalse(first['has_previous']);self.assertEqual(first['next_cursor'],{'conversation_id':'c','node_id':'n099'})
  two=p.read('conversation',{'conversation_id':'c','cursor':first['next_cursor']});self.assertEqual((two['position_start'],two['position_end']),(101,200));self.assertTrue(two['has_previous']);self.assertIsNone(two['previous_cursor'])
  three=p.read('conversation',{'conversation_id':'c','cursor':two['next_cursor']});self.assertEqual((three['position_start'],three['position_end'],three['page_nodes']),(201,205,5));self.assertFalse(three['has_more']);self.assertIsNone(three['next_cursor']);self.assertEqual(three['previous_cursor'],first['next_cursor']);self.assertEqual(p.read('conversation',{'conversation_id':'c','cursor':three['previous_cursor']}),two)
  keys=[x['node_id'] for z in (first,two,three) for x in z['evidence']];self.assertEqual(keys,d.nodes['c']);self.assertEqual(len(keys),len(set(keys)));self.assertTrue(all('body_text' not in x for x in first['evidence']))
  self.assertEqual(first['order'],'SOURCE_NODE_ID_NOT_CHRONOLOGY');self.assertFalse(first['execution_authorized']);self.assertIn(("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY",()),d.calls)
 def test_unknown_and_empty_no_false_completeness(self):
  d,p=self.make()
  self.assertIsNone(p.read('conversation',{'conversation_id':'missing'})['stored_nodes'])
  z=p.read('conversation',{'conversation_id':'empty'});self.assertEqual(z['stored_nodes'],0);self.assertEqual(z['evidence'],[]);self.assertIsNone(z['position_start'])
  z=p.read('conversation',{'conversation_id':'c','cursor':{'conversation_id':'c','node_id':'n204'}});self.assertEqual(z['page_nodes'],0);self.assertTrue(z['has_previous']);self.assertFalse(z['has_more'])
 def test_foreign_and_invalid_cursor(self):
  d,p=self.make()
  for args in ({'conversation_id':'c','cursor':{'conversation_id':'foreign','node_id':'f1'}},{'conversation_id':'c','cursor':{'conversation_id':'c','node_id':'f1'}},{'conversation_id':'c','cursor':{'conversation_id':'c','node_id':''}},{'conversation_id':'c','cursor':None},{'conversation_id':'c','cursor':{'conversation_id':'c','node_id':'n0','extra':True}},{'conversation_id':'c','limit':1000},{'conversation_id':'missing','cursor':{'conversation_id':'missing','node_id':'n001'}}):
   with self.assertRaises(Closed,msg=str(args)):p.read('conversation',args)
  for bad in ('foreign','duplicate','partial','hash','database'):
   d.bad=bad
   with self.assertRaises(Closed,msg=bad):p.read('conversation',{'conversation_id':'c'})
  d.bad='previous'
  with self.assertRaises(Closed):p.read('conversation',{'conversation_id':'c','cursor':{'conversation_id':'c','node_id':'n099'}})
 def test_owner_role_and_generic_failure(self):
  d,p=self.make();f=Fixture();h={'origin':O,'host':O[8:],'content-type':'application/json'};raw=json.dumps({'action':'read','operation':'conversation','args':{'conversation_id':'c','cursor':{'conversation_id':'c','node_id':'n099'}}}).encode()
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],401);self.assertFalse(d.calls)
  f.active=True;h['cookie']=COOKIE+'='+C;self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],200)
  d.bad='database';r=handler('POST','/api/portfolio',h,raw,f.auth,p);self.assertEqual(r[0],503);self.assertEqual(json.loads(r[2]),{'status':'PRIVATE_RUNTIME_CLOSED'})
  f.verified=False;self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],401)
  d.role='portfolio_owner'
  with self.assertRaises(Closed):p.read('conversation',{'conversation_id':'c'})
if __name__=='__main__':unittest.main()
