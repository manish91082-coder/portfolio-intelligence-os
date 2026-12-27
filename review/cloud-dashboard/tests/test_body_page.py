import unittest,hashlib,json
from p34.body_page import window,PAGE
from p34.backend import Closed,check,Portfolio
import test_cloud
from p34.project_evidence import project_read,FIELDS
class BodyPages(unittest.TestCase):
 def setUp(self):
  self.body='अ😀e\u0301'*9001
  self.h=hashlib.sha256(self.body.encode()).hexdigest()
  self.args={'conversation_id':'c','node_id':'n'}
 def test_unicode_complete_and_repeatable(self):
  pages=[];a=dict(self.args)
  while True:
   r=window(self.body,self.h,a);pages.append(r)
   self.assertLessEqual(len(r['body_text']),PAGE);self.assertEqual(r['body_total'],len(self.body))
   if r['body_next_offset'] is None:break
   a.update(body_offset=r['body_next_offset'],expected_body_sha256=self.h)
  self.assertEqual(''.join(p['body_text'] for p in pages),self.body)
  self.assertEqual([p['body_offset'] for p in pages],[0,16000,32000])
  self.assertEqual([p['body_previous_offset'] for p in pages],[None,0,16000])
  self.assertEqual(window('',hashlib.sha256(b'').hexdigest(),{})['body_end'],0)
 def test_invalid_offsets_digest_and_cap(self):
  for x in (-1,1,True,1.0,1048576,160000):
   a={**self.args,'body_offset':x,'expected_body_sha256':self.h}
   with self.assertRaises(Closed):
    check('evidence',a);window(self.body,self.h,a)
  for a in ({**self.args,'body_offset':0},{**self.args,'expected_body_sha256':self.h},{**self.args,'body_offset':0,'expected_body_sha256':self.h.upper()},{**self.args,'body_offset':0,'expected_body_sha256':'f'*64}):
   with self.assertRaises(Closed):check('evidence',a);window(self.body,self.h,a)
  huge='😀'*262145
  with self.assertRaises(Closed):window(huge,hashlib.sha256(huge.encode()).hexdigest(),{})
 def test_global_owner_route_and_denial(self):
  c=test_cloud.Tests();f,db,p=c.setup();f.active=True;db.body=self.body
  def read(args,cookie='synthetic_session_123456789'):
   return c.req(f,p,{'action':'read','operation':'evidence','args':args},cookie=cookie)
  first=json.loads(read(self.args)[2]);self.assertEqual(first['body_text'],self.body[:16000])
  a={**self.args,'body_offset':16000,'expected_body_sha256':self.h}
  self.assertEqual(json.loads(read(a)[2])['body_text'],self.body[16000:32000])
  self.assertEqual(read(a,None)[0],401)
  self.assertEqual(read({**a,'node_id':'foreign'})[0],503)
  self.assertEqual(read({**a,'expected_body_sha256':'f'*64})[0],503)
  db.mismatch=True;self.assertNotIn('body_text',json.loads(read(a)[2]))
 def test_project_scope_reverified(self):
  a={**self.args,'project_id':'P01','body_offset':16000,'expected_body_sha256':self.h};check('project_evidence',a)
  record=('P01','c','n','user',self.h,'APPROVED_PRIMARY',*(['b'*64]*4),1,'Fixture',self.body)
  def rows(sql,params=()):
   if 'manifest WHERE' in sql:return [('a'*64,'b'*64,'fixture-project')]
   return [record] if params==('P01','c','n') else []
  def read(a):return project_read(rows,'project_evidence',a,'a'*64,'b'*64,'fixture-project')
  self.assertEqual(read(a)['evidence'][0]['body_text'],self.body[16000:32000])
  self.assertEqual(read({**a,'project_id':'P02'})['status'],'NO_APPROVED_MATCH')
  with self.assertRaises(Closed):read({**a,'expected_body_sha256':'f'*64})
  self.assertEqual(project_read(rows,'project_evidence',a,None,'b'*64,'fixture-project')['status'],'PROJECT_EVIDENCE_NOT_BOUND')
