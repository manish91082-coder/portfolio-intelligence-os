import copy,hashlib,json,unittest
from datetime import datetime,timezone,timedelta
from p34.control_center import ControlCenter,InvalidManifest,load,PIN,MAX_BYTES
from p34.backend import Portfolio,Closed
import test_cloud as cloud
from test_cloud import Fixture,H,SOURCE_PROJECT,C

NOW=datetime(2026,1,1,12,tzinfo=timezone.utc)
def fixture():
 return {'schema_version':'p34-control-center/v1','manifest_id':'pcc-20260101-120000Z','generated_at':'2026-01-01T12:00:00Z','allowed_hosts':['fixture-app.fixture-tenant.chatgpt.site'],'github_owner':'fixture-owner','projects':[{'id':'FIX-1','name':'Synthetic project','status':'Reviewed','status_class':'LIVE_VERIFIED','summary':'Fictional context','next_review':'Check source','verified_date':'2026-01-01','task_ids':['task-1'],'archive_project_id':'P32','links':[{'role':'CURRENT_APP','audience':'OWNER_ONLY','label':'Synthetic app','url':'https://fixture-app.fixture-tenant.chatgpt.site/','verified_date':'2026-01-01','version':'v1','sha256':'a'*64}]}],'tasks':[{'id':'task-1','name':'Synthetic task','status':'TODO','blocked':True,'waiting_on':'OWNER','next_review':'Check fixture','updated_at':'2026-01-01T11:00:00Z','project_ids':['FIX-1']}]}
def pack(m):return json.dumps(m,separators=(',',':')).encode()
def build(m=None,clock=lambda:NOW):
 raw=pack(m or fixture());return ControlCenter(raw,hashlib.sha256(raw).hexdigest(),clock)
class ControlTests(unittest.TestCase):
 def test_bound_unbound_stale(self):
  self.assertIsNone(load({},'owner-test'))
  clock=[NOW];c=build(clock=lambda:clock[0]);d=c.read();self.assertEqual(d['manifest'],fixture());d['manifest']['projects'].clear();self.assertEqual(c.read()['manifest'],fixture());clock[0]+=timedelta(hours=49);self.assertIsNone(c.read()['manifest']);self.assertEqual(c.read()['status'],'CONTROL_CENTER_STALE')
 def test_pin_mode_and_wrong_hash(self):
  raw=pack(fixture());pin=hashlib.sha256(raw).hexdigest()
  for mode in ['owner-verification','bootstrap-closed']:
   with self.assertRaises(Closed):load({PIN:pin},mode,lambda:raw)
  for value in ['', 'a'*64]:
   with self.assertRaises(Closed):load({PIN:value},'owner-test',lambda:raw)
  self.assertEqual(load({PIN:pin},'owner-test',lambda:raw,lambda:NOW).read()['manifest'],fixture())
 def test_invalid_links(self):
  for url in ['https://evil.example/','https://fixture-app.fixture-tenant.chatgpt.site/?x=1','https://fixture-app.fixture-tenant.chatgpt.site:443/','https://fixture-app.fixture-tenant.chatgpt.site/%2e','https://github.com/foreign/repo','https://drive.google.com/file/d/abcdefghijk/view#x','javascript:alert(1)','https://fixture-app.fixture-tenant.chatgpt.site/a/../']:
   m=fixture();m['projects'][0]['links'][0]['url']=url
   with self.subTest(url=url),self.assertRaises(InvalidManifest):build(m)
 def test_exact_scope_and_fields(self):
  for change in [lambda m:m['tasks'][0].update(project_ids=['FOREIGN']),lambda m:m['projects'][0].update(task_ids=[]),lambda m:m['projects'][0].update(raw='private'),lambda m:m['projects'][0]['links'][0].update(audience='UNKNOWN'),lambda m:m['projects'][0]['links'][0].update(verified_date=None),lambda m:m['projects'][0].update(summary='password: unsafe'),lambda m:m['projects'][0].update(summary='a@example.test')]:
   m=fixture();change(m)
   with self.assertRaises(InvalidManifest):build(m)
 def test_duplicate_and_cap_and_future(self):
  for raw in [b'{"schema_version":"x","schema_version":"y"}',b'x'*(MAX_BYTES+1)]:
   with self.assertRaises(InvalidManifest):ControlCenter(raw,hashlib.sha256(raw).hexdigest(),lambda:NOW)
  with self.assertRaises(InvalidManifest):build(clock=lambda:NOW-timedelta(minutes=6))
 def test_route_no_db_and_owner_denial(self):
  f=Fixture();p=Portfolio(lambda: self.fail('No DB allowed'),H,4,SOURCE_PROJECT,control_center=build());req=cloud.Tests().req
  b={'action':'read','operation':'project_control_center','args':{}}
  self.assertEqual(req(f,p,b)[0],401);f.active=True
  res=req(f,p,b,cookie=C);self.assertEqual(res[0],200);self.assertIn(b'Synthetic project',res[2])
  self.assertEqual(req(f,p,{**b,'args':{'project_id':'FIX-1'}},cookie=C)[0],503)
  f.active=False;self.assertEqual(req(f,p,b,cookie=C)[0],401)
