import unittest,json
from test_cloud import Fixture,DB,H,SOURCE_PROJECT,COOKIE,C,O
from p34.backend import Portfolio,Closed
from p34.http import handler
from p34.capture_status import reviewed_metadata
class Tests(unittest.TestCase):
 def test_closed_current_reader(self):
  db=DB();p=Portfolio(lambda:db,H,4,SOURCE_PROJECT)
  result=p.read('capture_status',{})
  self.assertEqual([x['generation'] for x in result['items']],['V2','V3'])
  self.assertTrue(all(x['counts'] is None and x['admission_state']=='UNKNOWN_NOT_BOUND' for x in result['items']))
  self.assertFalse(result['body_access_authorized'])
  self.assertFalse(any('p34_capture' in q or 'p34_increment' in q for q,_ in db.calls))
  for a in ({'capture_sha':H},{'rowset_sha':H},{'generation':'V3'},{'project_id':'P32'}):
   with self.assertRaises(Closed):p.read('capture_status',a)
  db.role='portfolio_owner'
  with self.assertRaises(Closed):p.read('capture_status',{})
 def test_real_handler_auth(self):
  f=Fixture();d=DB();p=Portfolio(lambda:d,H,4,SOURCE_PROJECT)
  raw=json.dumps({'action':'read','operation':'capture_status','args':{}}).encode()
  h={'origin':O,'host':O[8:],'content-type':'application/json'}
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],401)
  self.assertFalse(d.calls)
  f.active=True;h['cookie']=COOKIE+'='+C
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],200)
  f.verified=False
  self.assertEqual(handler('POST','/api/portfolio',h,raw,f.auth,p)[0],401)
 def test_future_receipt_exact_and_pending(self):
  pin=dict(generation='V3',capture_sha='1'*64,rowset_sha='2'*64,manifest_sha='3'*64,source_sha=H,source_project=SOURCE_PROJECT,admission_receipt_sha=None)
  row={**pin,'threads':1,'messages':5,'complete_visible':3,'omitted':2,'stored_bodies':0}
  result=reviewed_metadata(row,pin);self.assertEqual(result['counts']['pending_complete_bodies'],3);self.assertEqual(result['admission_state'],'NOT_ADMITTED')
  self.assertFalse(result['body_access_authorized']);self.assertFalse(result['execution_authorized'])
  for change in ({'capture_sha':'4'*64},{'rowset_sha':'4'*64},{'source_project':'wrong-project-12345678'},{'generation':'V2'},{'omitted':1},{'stored_bodies':4},{'threads':True},{'body_text':'synthetic secret'}):
   with self.assertRaises(Closed):reviewed_metadata({**row,**change},pin)
  pin['admission_receipt_sha']='5'*64
  with self.assertRaises(Closed):reviewed_metadata({**row,**pin},pin)
  result=reviewed_metadata({**row,**pin,'stored_bodies':3},pin)
  self.assertEqual(result['admission_state'],'VERIFIED_RECEIPT');self.assertFalse(result['body_access_authorized'])
if __name__=='__main__':unittest.main()
