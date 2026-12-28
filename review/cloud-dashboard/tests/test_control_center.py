import copy,hashlib,json,unittest,os,tempfile,threading,time
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
from p34.control_center import ControlCenter,InvalidManifest,load,PIN,MAX_BYTES,UnavailableControlCenter,defer_load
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
  for value,reason in [('', 'PIN_INVALID'),('a'*64,'HASH_MISMATCH')]:
   self.assertEqual(load({PIN:value},'owner-test',lambda:raw).read()['admission_reason'],reason)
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

 def test_feature_only_admission_errors_and_no_payload(self):
  def bind(raw,pin=None,clock=lambda:NOW):
   return load({PIN:pin if pin is not None else hashlib.sha256(raw).hexdigest()},'owner-test',lambda:raw,clock).read()
  bad=fixture();bad['projects'][0]['task_ids']=[]
  for result,reason in [(bind(b''),'FILE_SIZE'),(bind(b'x'*(MAX_BYTES+1)),'FILE_SIZE'),(bind(pack(bad)),'SCHEMA_INVALID'),(bind(b'{\"schema_version\":\"x\"}'),'SCHEMA_INVALID'),(bind(pack(fixture()),clock=lambda:NOW-timedelta(minutes=6)),'TIME_INVALID')]:
   self.assertEqual(result,{'scope':'owner_reviewed_project_control_center','status':'CONTROL_CENTER_UNAVAILABLE','execution_authorized':False,'approval_authorized':False,'manifest':None,'manifest_sha256':None,'admission_reason':reason})
  raw=pack(fixture());pin=hashlib.sha256(raw).hexdigest()
  def boom():raise RuntimeError('SYNTHETIC_PRIVATE_VALUE_MUST_NEVER_BE_OUTPUT')
  result=load({PIN:pin},'owner-test',boom).read()
  self.assertEqual(result['admission_reason'],'INTERNAL');self.assertNotIn('PRIVATE_VALUE',json.dumps(result))
  self.assertEqual(UnavailableControlCenter('SYNTHETIC_PRIVATE_SECRET').read()['admission_reason'],'INTERNAL')
 def test_real_fictional_file_regular_symlink_directory_and_missing(self):
  raw=pack(fixture());pin=hashlib.sha256(raw).hexdigest()
  with tempfile.TemporaryDirectory(prefix='p34-fixture-') as td:
   f=Path(td)/'fictional.json';alias=Path(td)/'fictional-link.json'
   with patch('p34.control_center.FILE',str(f)):
    self.assertEqual(load({PIN:pin},'owner-test',clock=lambda:NOW).read()['admission_reason'],'FILE_MISSING')
    f.write_bytes(raw)
    self.assertEqual(load({PIN:pin},'owner-test',clock=lambda:NOW).read()['manifest'],fixture())
    f.write_bytes(b'x'*(MAX_BYTES+1))
    self.assertEqual(load({PIN:pin},'owner-test',clock=lambda:NOW).read()['admission_reason'],'FILE_SIZE')
    f.write_bytes(raw+b' ')
    self.assertEqual(load({PIN:pin},'owner-test',clock=lambda:NOW).read()['admission_reason'],'HASH_MISMATCH')
    f.write_bytes(raw)
   alias.symlink_to(f)
   with patch('p34.control_center.FILE',str(alias)):
    self.assertEqual(load({PIN:pin},'owner-test',clock=lambda:NOW).read()['admission_reason'],'FILE_TYPE_OR_SYMLINK')
   with patch('p34.control_center.FILE',td):
    self.assertEqual(load({PIN:pin},'owner-test',clock=lambda:NOW).read()['admission_reason'],'FILE_TYPE_OR_SYMLINK')
   with patch('p34.control_center.os.open',side_effect=PermissionError('FICTIONAL_PERMISSION_DETAIL')):
    self.assertEqual(load({PIN:pin},'owner-test',clock=lambda:NOW).read()['admission_reason'],'FILE_ACCESS')
 def test_unavailable_route_owner_only_and_legacy_summary_survives(self):
  f=Fixture();raw=pack(fixture());unavailable=load({PIN:'b'*64},'owner-test',lambda:raw)
  p=Portfolio(lambda:cloud.DB(),H,4,SOURCE_PROJECT,control_center=unavailable);req=cloud.Tests().req
  b={'action':'read','operation':'project_control_center','args':{}};summary={'action':'read','operation':'summary','args':{}}
  self.assertEqual(req(f,p,b)[0],401)
  f.active=True
  self.assertEqual(req(f,p,summary,cookie=C)[0],200)
  res=req(f,p,b,cookie=C);self.assertEqual(res[0],200);self.assertEqual(json.loads(res[2])['admission_reason'],'HASH_MISMATCH');self.assertIn('no-store',res[1]['Cache-Control']);self.assertNotIn(b'Synthetic project',res[2])
  f.active=False;self.assertEqual(req(f,p,b,cookie=C)[0],401)

 def test_deferred_file_never_touched_before_first_authorized_read_and_once_only(self):
  raw=pack(fixture());pin=hashlib.sha256(raw).hexdigest()
  calls=[];marks=[]
  d=defer_load({PIN:pin},'owner-test',lambda:calls.append(1) or raw,lambda:NOW,lambda a,b:marks.append((a,b)))
  self.assertEqual(calls,[]);self.assertEqual(marks,[])
  f=Fixture();p=Portfolio(lambda:self.fail('No DB allowed'),H,4,SOURCE_PROJECT,control_center=d);req=cloud.Tests().req
  body={'action':'read','operation':'project_control_center','args':{}}
  self.assertEqual(req(f,p,body)[0],401);self.assertEqual(calls,[])
  f.active=True;res=req(f,p,body,cookie=C)
  self.assertEqual(res[0],200);self.assertEqual(json.loads(res[2])['manifest'],fixture())
  self.assertEqual(calls,[1]);self.assertEqual(marks,[('CONTROL_FILE','BEGIN'),('CONTROL_FILE','PASS')])
  req(f,p,body,cookie=C);self.assertEqual(calls,[1]);f.active=False;self.assertEqual(req(f,p,body,cookie=C)[0],401)
 def test_slow_optional_mount_returns_pending_no_new_worker_no_legacy_block(self):
  raw=pack(fixture());pin=hashlib.sha256(raw).hexdigest();release=threading.Event();started=threading.Event();calls=[];marks=[]
  def slow():
   calls.append(1);started.set()
   if not release.wait(5):raise RuntimeError('fixture release timeout')
   return raw
  d=defer_load({PIN:pin},'owner-test',slow,lambda:NOW,lambda a,b:marks.append((a,b)))
  self.assertEqual(calls,[]);f=Fixture();f.active=True;p=Portfolio(lambda:cloud.DB(),H,4,SOURCE_PROJECT,control_center=d);req=cloud.Tests().req
  body={'action':'read','operation':'project_control_center','args':{}}
  try:
   t0=time.monotonic();r=req(f,p,body,cookie=C);self.assertLess(time.monotonic()-t0,1.5)
   self.assertEqual(json.loads(r[2])['status'],'CONTROL_CENTER_PENDING');self.assertIsNone(json.loads(r[2])['manifest'])
   self.assertTrue(started.is_set())
   r=req(f,p,body,cookie=C);self.assertEqual(json.loads(r[2])['status'],'CONTROL_CENTER_PENDING');self.assertEqual(calls,[1])
   self.assertEqual(req(f,p,{'action':'read','operation':'summary','args':{}},cookie=C)[0],200)
  finally:release.set()
  self.assertTrue(d._done.wait(2))
  self.assertEqual(json.loads(req(f,p,body,cookie=C)[2])['manifest'],fixture());self.assertEqual(calls,[1])
  self.assertEqual(marks,[('CONTROL_FILE','BEGIN'),('CONTROL_FILE','PASS')])
 def test_deferred_bad_pin_mode_and_bad_file_fail_closed_once(self):
  raw=pack(fixture());calls=[];marks=[]
  def wrong():calls.append(1);return raw
  self.assertIsNone(defer_load({},'owner-test',wrong))
  with self.assertRaises(Closed):defer_load({PIN:'b'*64},'owner-verification',wrong)
  self.assertEqual(defer_load({PIN:''},'owner-test',wrong).read()['admission_reason'],'PIN_INVALID');self.assertEqual(calls,[])
  d=defer_load({PIN:'b'*64},'owner-test',wrong,diagnostic=lambda a,b:marks.append((a,b)))
  self.assertEqual(d.read()['admission_reason'],'HASH_MISMATCH');self.assertEqual(d.read()['admission_reason'],'HASH_MISMATCH');self.assertEqual(calls,[1]);self.assertEqual(marks,[('CONTROL_FILE','BEGIN'),('CONTROL_FILE','HASH_MISMATCH')])
