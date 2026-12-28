"""Fixed owner-read operations for existing P34 PostgreSQL migration schema."""
import hashlib,re
class Closed(Exception): pass
from .project_evidence import project_read,HASH
from .body_page import check as body_check,window as body_window
from .conversation_page import validate as conversation_args,read as conversation_read
from .source_coverage import read as coverage_read
from .capture_status import unavailable as capture_status_unbound
from .source_association import validate_pins as assoc_pins,validate_args as assoc_args,read as assoc_read
from .workstream_overlay import validate_args as overlay_args,validate_pins as overlay_pins,read as overlay_read
from .search_page import literal_page,SEARCH_OPS
from .candidate_review import OPS as REVIEW_OPS,validate as review_validate,review_read
from .historical_explorer import OPS as EXPLORER_OPS,check as explorer_check,read as explorer_read
from .control_center import empty as control_empty
OPS={'source_coverage','source_associations','overlay_workstreams','capture_status','project_evidence_search','project_evidence_browse','project_evidence','summary','projects','context','search','evidence','conversations','conversation','research','science','patents','economics','decisions','tasks','resources','documents','graph','hybrid','agents','automation','audit','recovery'}
OPS=OPS|REVIEW_OPS|EXPLORER_OPS|{'project_control_center'}
PROJECT=re.compile(r'P(?:[0-2][0-9]|3[0-4])\Z')
def exact(v,keys):return type(v) is dict and set(v)==set(keys)
def string(s,n):return type(s) is str and 0<len(s)<=n and not any(ord(c)<32 for c in s)
def check(op,args):
 if op not in OPS or type(args) is not dict:raise Closed()
 if op=='source_associations':assoc_args(args)
 elif op=='overlay_workstreams':overlay_args(args)
 elif op in EXPLORER_OPS:explorer_check(op,args,PROJECT)
 elif op in REVIEW_OPS:review_validate(op,args,PROJECT)
 elif op in {'project_evidence_search','project_evidence_browse','project_evidence'}:
  keys=['project_id','q','offset'] if op=='project_evidence_search' else ['project_id','offset'] if op=='project_evidence_browse' else ['project_id','conversation_id','node_id']
  if op=='project_evidence_browse' and 'order' in args:
   if args['order']!='conversation_updated_desc' or type(args['order']) is not str:raise Closed()
   keys+=['order']
   if type(args.get('offset')) is not int or args['offset']%20:raise Closed()
  if op=='project_evidence':body_check(args,keys)
  if (op!='project_evidence' and not exact(args,keys)) or not isinstance(args['project_id'],str) or not PROJECT.fullmatch(args['project_id']):raise Closed()
  if op in {'project_evidence_search','project_evidence_browse'} and (type(args['offset']) is not int or not 0<=args['offset']<=100000):raise Closed()
  if op=='project_evidence_search' and not string(args['q'],200):raise Closed()
  if op=='project_evidence' and not all(string(args[k],200) for k in ('conversation_id','node_id')):raise Closed()
 elif op in {'context','decisions','tasks','graph'}:
  if not exact(args,['project_id']) or not PROJECT.fullmatch(args['project_id'] if type(args['project_id']) is str else ''):raise Closed()
 elif op in SEARCH_OPS:
  if not (exact(args,['q']) or exact(args,['q','cursor'])) or not string(args['q'],200):raise Closed()
  if 'cursor' in args and (not exact(args['cursor'],['conversation_id','node_id']) or not all(string(v,200) for v in args['cursor'].values())):raise Closed()
 elif op=='evidence':
  body_check(args,['conversation_id','node_id'])
  if not all(string(args[k],200) for k in ('conversation_id','node_id')):raise Closed()
 elif op=='conversation':conversation_args(args)
 elif op=='conversations':
  if not exact(args,['offset']) or type(args['offset']) is not int or not 0<=args['offset']<=100000:raise Closed()
 elif args:raise Closed()
def clean_record(rec):
 if type(rec) is not dict:raise Closed()
 return {k:str(rec.get(k) or '')[:1000] for k in ('name','cluster','status','next_action','governance_note','source_confidence')}
def integer(v):
 if type(v) is not int or v<0:raise Closed()
 return v
class Portfolio:
 def __init__(self,connect,source_sha,target,expected_source_project,expected_mapping_sha=None,expected_review_projection_sha=None,expected_attachment_snapshot_sha=None,expected_increment_fixture_sha=None,expected_workstream_overlay_pins=None,expected_source_association_pins=None,control_center=None):
  if not re.fullmatch(r'[0-9a-f]{64}',source_sha or '') or type(target) is not int or target<1:raise Closed()
  if type(expected_source_project) is not str or not re.fullmatch(r'[a-z][a-z0-9-]{1,63}-[0-9]{8}',expected_source_project):raise Closed()
  if expected_mapping_sha is not None and (type(expected_mapping_sha) is not str or not HASH.fullmatch(expected_mapping_sha)):raise Closed()
  if expected_review_projection_sha is not None and (expected_mapping_sha is None or type(expected_review_projection_sha) is not str or not HASH.fullmatch(expected_review_projection_sha)):raise Closed()
  assoc_pins(expected_source_association_pins)
  self.expected_source_association_pins=expected_source_association_pins
  overlay_pins(expected_workstream_overlay_pins)
  self.expected_workstream_overlay_pins=expected_workstream_overlay_pins
  self.expected_review_projection_sha=expected_review_projection_sha
  for pin in (expected_attachment_snapshot_sha,expected_increment_fixture_sha):
   if pin is not None and (type(pin) is not str or not HASH.fullmatch(pin)):raise Closed()
  self.expected_attachment_snapshot_sha,self.expected_increment_fixture_sha=expected_attachment_snapshot_sha,expected_increment_fixture_sha
  self.connect,self.source,self.target,self.expected_source_project,self.expected_mapping_sha=connect,source_sha,target,expected_source_project,expected_mapping_sha
  self.control_center=control_center
 def read(self,op,args):
  check(op,args)
  if op=='project_control_center':return self.control_center.read() if self.control_center is not None else control_empty('CONTROL_CENTER_NOT_BOUND')
  with self.connect() as conn:
   with conn.cursor() as cur:
    cur.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED, READ ONLY" if op in ('overlay_workstreams','source_associations') else "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY" if (op in REVIEW_OPS and self.expected_review_projection_sha is not None) or op in EXPLORER_OPS or op in ('source_coverage','conversation','evidence','project_evidence') or (op=='project_evidence_browse' and 'order' in args) else "SET TRANSACTION READ ONLY")
    cur.execute("SET LOCAL statement_timeout='3000ms'")
    if op in ('overlay_workstreams','source_associations'):
     cur.execute("SET LOCAL idle_in_transaction_session_timeout='3000ms'")
     cur.execute("SET LOCAL lock_timeout='1000ms'")
    cur.execute("SELECT current_user, current_setting('transaction_read_only')")
    if cur.fetchone()!=('p34_dashboard_reader','on'):raise Closed()
    cur.execute("SELECT current_database(),rolsuper,rolcreaterole,rolcreatedb,rolreplication,rolbypassrls,EXISTS(SELECT 1 FROM pg_auth_members m WHERE m.member=r.oid) FROM pg_roles r WHERE rolname=current_user")
    if cur.fetchone()!=('portfolio',False,False,False,False,False,False):raise Closed()
    cur.execute("SELECT project_id,source_sha256 FROM p34.runtime_identity WHERE singleton=true")
    if cur.fetchall()!=[(self.expected_source_project,self.source)]:raise Closed()
    def rows(sql,params=()):cur.execute(sql,params);return cur.fetchall()
    def recs(rs):return [{'project_id':r[0],**clean_record(r[1])} for r in rs]
    if op=='source_coverage':return coverage_read(rows,self.expected_mapping_sha,self.source,self.expected_source_project)
    if op=='source_associations':return assoc_read(rows,args,self.expected_source_association_pins)
    if op=='overlay_workstreams':return overlay_read(rows,args,self.expected_workstream_overlay_pins)
    if op=='capture_status':return capture_status_unbound()
    if op in EXPLORER_OPS:return explorer_read(rows,op,args,self.expected_review_projection_sha,self.expected_mapping_sha,self.source,self.expected_source_project,self.expected_attachment_snapshot_sha,self.expected_increment_fixture_sha)
    if op in REVIEW_OPS:return review_read(rows,op,args,self.expected_review_projection_sha,self.expected_mapping_sha,self.source,self.expected_source_project)
    if op in {'project_evidence_search','project_evidence_browse','project_evidence'}:return project_read(rows,op,args,self.expected_mapping_sha,self.source,self.expected_source_project)
    if op=='summary':
     n,c,p,b=rows('SELECT (SELECT count(*) FROM p34.messages),(SELECT count(*) FROM p34.conversations),(SELECT count(*) FROM p34.project_registry),(SELECT count(*) FROM p34.import_receipts)')[0]
     n,c,p,b=map(integer,(n,c,p,b))
     return {'messages':n,'conversations':c,'projects':p,'import_batches':b,'target_messages':self.target,'remaining_estimate':max(0,self.target-n),'counts_only':True,'count_target_reached':n==self.target,'count_scope':'CURRENT_READER_DB','independent_reconciliation':'NOT_BOUND_IN_RUNTIME','migration_verified_complete':False,'status':'COUNT_TARGET_REACHED_RECONCILIATION_REQUIRED' if n==self.target else 'PARTIAL_OR_COUNT_MISMATCH_RECONCILIATION_REQUIRED','authority':'Read-only counts from currently connected private database; counts do not prove all source hashes or keys match.'}
    if op=='projects': return {'items':recs(rows("SELECT project_id,record FROM p34.project_registry ORDER BY project_id LIMIT 100")),'authority':'Historical private registry; no execution approval'}
    if op in {'context','decisions','tasks','graph'}:
     found=recs(rows("SELECT project_id,record FROM p34.project_registry WHERE project_id=%s LIMIT 1",(args['project_id'],)))
     return {'items':found,'authority':'Historical registry only; no live task, relationship or decision verification','graph_available':False,'execution_authorized':False}
    if op=='conversations':
     return {'items':[{'conversation_id':r[0],'title':r[1][:240]} for r in rows("SELECT conversation_id,coalesce(title,'') FROM p34.conversations ORDER BY updated_at DESC NULLS LAST,conversation_id LIMIT 50 OFFSET %s",(args['offset'],))],'offset':args['offset'],'limit':50,'authority':'Partial migrated conversation index'}
    if op=='conversation':return conversation_read(rows,args)
    if op in SEARCH_OPS:return literal_page(rows,op,args)
    if op=='evidence':
     found=rows("SELECT n.conversation_id,n.node_id,n.author_role,CASE WHEN octet_length(n.body_text)<=1048576 THEN n.body_text ELSE NULL END AS body_text,n.body_sha256,coalesce(c.title,'') FROM p34.messages n JOIN p34.conversations c USING(conversation_id) WHERE n.conversation_id=%s AND n.node_id=%s LIMIT 1",(args['conversation_id'],args['node_id']))
     if not found:return {'status':'NOT_FOUND'}
     if len(found)!=1 or tuple(found[0][:2])!=(args['conversation_id'],args['node_id']):raise Closed()
     r=found[0];
     if r[3] is None:return {'status':'RECORD_TOO_LARGE_OR_MISSING','hash_verified':False}
     body=r[3];valid=hashlib.sha256(body.encode()).hexdigest()==r[4]
     if not valid:return {'status':'HASH_MISMATCH','hash_verified':False}
     return {'conversation_id':r[0],'node_id':r[1],'author_role':r[2],'body_sha256':r[4],'title':r[5][:240],**body_window(body,r[4],args),'hash_verified':True,'authority':'Source hash matched stored record; not evidence of factual accuracy'}
    if op in {'agents','automation','resources','documents','audit','recovery'}:
     return {'status':'NOT_VERIFIED','execution_authorized':False,'authority':'Private inventory/telemetry/recovery integration not yet bound to cloud adapter; no action available'}
    raise Closed()
def dsn_endpoint(dsn,expected_endpoint=None):
 # Server-only scope check; never allow browser authority or expose malformed DSN values.
 from urllib.parse import urlsplit,parse_qs
 try:
  if type(dsn) is not str or not dsn or any(ord(c)<=32 or ord(c)==127 for c in dsn):raise Closed()
  u=urlsplit(dsn);params=parse_qs(u.query,keep_blank_values=True,strict_parsing=True)
  if u.scheme not in ('postgresql','postgres') or u.username!='p34_dashboard_reader' or not u.hostname or not u.hostname.endswith('.neon.tech') or u.path!='/portfolio' or u.fragment or not u.password or u.port not in (None,5432) or set(params)-{'sslmode','channel_binding'} or params.get('sslmode')!=['verify-full'] or params.get('channel_binding')!=['require']:raise Closed()
  if expected_endpoint is not None:
   # Require exact separately provider-verified direct endpoint, and literal URI authority
   # agreement (no parser normalization, alternate host, multi-host, encoded hostname or pooler).
   if type(expected_endpoint) is not str or not re.fullmatch(r'ep-[a-z0-9][a-z0-9-]*(?:\.[a-z0-9][a-z0-9-]*)*\.neon\.tech',expected_endpoint) or len(expected_endpoint)>253 or any(len(x)>63 or x.endswith('-') for x in expected_endpoint.split('.')) or expected_endpoint.split('.')[0].endswith('-pooler'):raise Closed()
   if u.hostname!=expected_endpoint or u.netloc.count('@')!=1 or u.netloc.rsplit('@',1)[1] not in (expected_endpoint,expected_endpoint+':5432'):raise Closed()
  return u.hostname
 except (ValueError,TypeError,UnicodeError):raise Closed() from None

def postgres_connector(dsn,expected_endpoint=None):
 dsn_endpoint(dsn,expected_endpoint)
 import psycopg
 if psycopg.pq.version()<160000:raise Closed()
 return lambda:psycopg.connect(dsn,connect_timeout=5,application_name='p34-dashboard-read',sslmode='verify-full',sslrootcert='system',channel_binding='require')
