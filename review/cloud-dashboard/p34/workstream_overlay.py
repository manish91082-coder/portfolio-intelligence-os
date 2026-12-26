"""Separately gated index metadata, never approved project membership or actions."""
import datetime,re
HASH=re.compile(r'[a-f0-9]{64}\Z')
ID=re.compile(r'[A-Z0-9][A-Z0-9-]{0,31}\Z')
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9 ()-]{0,199}\Z')
TOKEN=re.compile(r'[A-Za-z0-9_-]{24,}')
CREDENTIAL=re.compile(r'(?:^|[^a-z0-9])(?:password|secret|credentials?|bearer|tokens?|api[ -]?key)(?:[^a-z0-9]|$)',re.I)
COHORT='INDEX_WORKSTREAM_CANDIDATE'
SNAPSHOT_STATE='INDEX_ONLY_REVIEW'
LIMIT=20
BACKUP={'FOLDER_READY_BACKUP_PENDING','VERIFIED_SOURCE_MEMO','VERIFIED_HISTORICAL_CURRENT_BACKUP_PENDING','VERIFIED_DELIVERABLE_BACKUP','LEGACY_SOURCE_CANDIDATE_UNVERIFIED'}
RESTORE={'NOT_TESTED','SOURCE_EQUIVALENCE_RECORDED','HISTORICAL_VERIFIED_CURRENT_PENDING','ARCHIVE_MEMBERS_VERIFIED'}
def validate_pins(pins):
 from .backend import Closed
 if pins is None:return
 if type(pins) is not tuple or len(pins)!=4 or type(pins[0]) is not int or not 1<=pins[0]<=2147483647 or any(type(x) is not str or not HASH.fullmatch(x) for x in pins[1:]):raise Closed()
def validate_args(args):
 from .backend import Closed
 if set(args) not in (set(),{'after_row'}):raise Closed()
 x=args.get('after_row')
 if x is not None and (type(x) is not int or not 2<=x<=59):raise Closed()
def _name(x):
 return type(x) is str and 1<=len(x.encode('utf-8'))<=200 and x==x.strip() and bool(NAME.fullmatch(x)) and not TOKEN.search(x) and not CREDENTIAL.search(x)
def _date(x):
 if type(x) is not str or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',x):return False
 try:return datetime.date(2000,1,1)<=datetime.date.fromisoformat(x)<=datetime.date(2100,12,31) and datetime.date.fromisoformat(x).isoformat()==x
 except ValueError:return False
def _read(rows,args,pins):
 from .backend import Closed,PROJECT
 validate_pins(pins);validate_args(args)
 after=args.get('after_row')
 base={'scope':'additional_indexed_workstreams','cohort':COHORT,'active':False,
  'allows_conversation_assignment':False,'execution_authorized':False,'after_row':after,
  'authority':'Separate historical index candidates; not approved project membership, operational status, restore proof or execution authority.'}
 if pins is None:return {**base,'status':'WORKSTREAM_OVERLAY_NOT_BOUND','items':[],'total_workstreams':None,'next_row':None}
 version,snapshot,manifest,rowset=pins
 summary_sql='SELECT * FROM p34_registry_overlay_review.reader_summary(%s,%s,%s,%s)'
 found=rows(summary_sql,pins)
 initial=found
 if len(found)!=1 or len(found[0])!=8:raise Closed()
 v,stamp,count,state,active,assignment,s,r=found[0]
 if type(v) is not int or v!=version or not isinstance(stamp,datetime.datetime) or stamp.utcoffset() is None or not 2000<=stamp.astimezone(datetime.timezone.utc).year<=2100 or type(count) is not int or not 0<=count<=58 or state!=SNAPSHOT_STATE or active is not False or assignment is not False or s!=snapshot or r!=rowset:raise Closed()
 found=rows('SELECT * FROM p34_registry_overlay_review.reader_page(%s,%s,%s,%s,%s,%s,%s)',(*pins,COHORT,after,LIMIT))
 fields=('workstream_id','workstream_name','index_backup_status','index_artifact_rows','index_restore_status','index_last_checked','source_row','source_range','source_row_sha','review_state','active','allows_conversation_assignment')
 items=[];prev=after or 1;seen=set()
 if len(found)>min(LIMIT,count) or (after is None and len(found)!=min(LIMIT,count)):raise Closed()
 for row in found:
  if len(row)!=len(fields):raise Closed()
  x=dict(zip(fields,row));n=x['source_row'];wid=x['workstream_id']
  if type(n) is not int or not prev<n<=59 or type(wid) is not str or not ID.fullmatch(wid) or TOKEN.search(wid) or CREDENTIAL.search(wid) or PROJECT.fullmatch(wid) or wid in seen or not _name(x['workstream_name']) or type(x['index_backup_status']) is not str or x['index_backup_status'] not in BACKUP or type(x['index_restore_status']) is not str or x['index_restore_status'] not in RESTORE or not _date(x['index_last_checked']):raise Closed()
  if type(x['index_artifact_rows']) is not int or not 0<=x['index_artifact_rows']<=100000 or x['source_range']!=f"'Project Index'!A{n}:L{n}" or type(x['source_row_sha']) is not str or not HASH.fullmatch(x['source_row_sha']) or x['review_state']!=COHORT or x['active'] is not False or x['allows_conversation_assignment'] is not False:raise Closed()
  prev=n;seen.add(wid);items.append(x)
 # READ COMMITTED: both DB functions must verify the same exact latest pins.
 # Recheck after page; do not return rows if the latest snapshot changed.
 if rows(summary_sql,pins)!=initial:raise Closed()
 return {**base,'status':'WORKSTREAM_OVERLAY_REVIEWED','version':version,'source_modified_at':stamp.astimezone(datetime.timezone.utc).isoformat(),'snapshot_sha':snapshot,'index_manifest_sha':manifest,'rowset_sha':rowset,
  'total_workstreams':count,'items':items,'next_row':prev if len(items)==LIMIT and count>LIMIT else None}

def read(rows,args,pins):
 from .backend import Closed
 try:return _read(rows,args,pins)
 except Closed:raise
 except Exception:raise Closed() from None
