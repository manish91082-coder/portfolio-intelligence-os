"""Historical source-association review metadata only; no assignment authority."""
import re
HASH=re.compile(r'[a-f0-9]{64}\Z')
ID=re.compile(r'[A-Z0-9][A-Z0-9-]{0,31}\Z')
TOKEN=re.compile(r'[A-Za-z0-9_-]{24,}')
CREDENTIAL=re.compile(r'(?:^|-)(?:PASSWORD|SECRET|CREDENTIALS?|BEARER|TOKENS?|API-?KEY)(?:-|$)')
COHORT='CANDIDATE'
STATE='SOURCE_ASSOCIATION_REVIEW_ONLY'
DIRECT='CURRENT_OWNER_NAMED_CAPTURE_REVIEW_ONLY'
HIST='EXACT_COMPLETE_USER_ROLE_PATTERN_REVIEW_ONLY'
LIMIT=20
FIELDS=('candidate_id','candidate_record_sha','target_kind','target_id','source_mode','capture_sha','manifest_sha','body_sha','byte_size','evidence_rule','source_ordinal','source_file_sha','page_no','fragment_ordinal','start_offset','end_offset','page_sha','chunk_sha','direct_naming_scope','historical_scope','review_state','authority','active','allows_assignment')
def _hash(v):return type(v) is str and bool(HASH.fullmatch(v))
def _int(v,a,b):return type(v) is int and a<=v<=b
def validate_pins(pins):
 from .backend import Closed
 if pins is not None and (type(pins) is not tuple or len(pins)!=3 or not _int(pins[0],1,2147483647) or not all(_hash(v) for v in pins[1:])):raise Closed()
def validate_args(a):
 from .backend import Closed
 if set(a) not in (set(),{'after_candidate'}):raise Closed()
 if a.get('after_candidate') is not None and not _hash(a['after_candidate']):raise Closed()
def _read(rows,args,pins):
 from .backend import Closed,PROJECT
 validate_pins(pins);validate_args(args)
 after=args.get('after_candidate')
 base={'scope':'historical_source_association_review','review_state':STATE,'authority':'NONE','active':False,'allows_assignment':False,'execution_authorized':False,'after_candidate':after}
 if pins is None:return {**base,'status':'SOURCE_ASSOCIATION_NOT_BOUND','items':[],'total_candidates':None,'next_candidate':None}
 version,manifest,rowset=pins
 summary_sql='SELECT * FROM p34_source_association_review.reader_summary(%s,%s,%s)'
 initial=rows(summary_sql,pins)
 if len(initial)!=1 or len(initial[0])!=8:raise Closed()
 v,count,state,authority,active,assignment,m,r=initial[0]
 if type(v) is not int or v!=version or not _int(count,1,100) or state!=STATE or authority!='NONE' or active is not False or assignment is not False or m!=manifest or r!=rowset:raise Closed()
 found=rows('SELECT * FROM p34_source_association_review.reader_page(%s,%s,%s,%s,%s,%s)',(*pins,COHORT,after,LIMIT))
 if len(found)>min(count,LIMIT) or (after is None and len(found)!=min(count,LIMIT)):raise Closed()
 items=[];prev=after or ''
 for row in found:
  if len(row)!=len(FIELDS):raise Closed()
  x=dict(zip(FIELDS,row));cid=x['candidate_id'];tid=x['target_id'];kind=x['target_kind'];mode=x['source_mode'];rule=x['evidence_rule']
  if not all(_hash(x[k]) for k in ('candidate_id','candidate_record_sha','capture_sha','manifest_sha','body_sha')) or cid<=prev or type(tid) is not str or not ID.fullmatch(tid) or TOKEN.search(tid) or CREDENTIAL.search(tid):raise Closed()
  if kind=='ORIGINAL_CANONICAL_REGISTRY':
   if not PROJECT.fullmatch(tid) or mode!='RAW_PAGE' or rule!='ORIGINAL_RAW_PAGE_DIRECTIVE':raise Closed()
  elif kind=='DORMANT_INDEX_WORKSTREAM':
   if PROJECT.fullmatch(tid) or mode!='FLAT_VISIBLE' or rule!='OVERLAY_FLAT_VISIBLE_DIRECTIVE':raise Closed()
  else:raise Closed()
  if not _int(x['byte_size'],1,1048576) or x['direct_naming_scope']!=DIRECT or x['historical_scope']!=HIST or x['review_state']!=COHORT or x['authority']!='NONE' or x['active'] is not False or x['allows_assignment'] is not False:raise Closed()
  if mode=='RAW_PAGE':
   if x['source_ordinal'] is not None or x['source_file_sha'] is not None or not _int(x['page_no'],1,5000) or not _int(x['fragment_ordinal'],0,4999) or not _int(x['start_offset'],0,0) or not _int(x['end_offset'],1,x['byte_size']) or not _hash(x['page_sha']) or not _hash(x['chunk_sha']):raise Closed()
  else:
   if not _int(x['source_ordinal'],0,4999) or not _hash(x['source_file_sha']) or any(x[k] is not None for k in ('page_no','fragment_ordinal','start_offset','end_offset','page_sha','chunk_sha')):raise Closed()
  prev=cid;items.append(x)
 if rows(summary_sql,pins)!=initial:raise Closed()
 return {**base,'status':'SOURCE_ASSOCIATION_CANDIDATES','version':version,'source_manifest_sha':manifest,'rowset_sha':rowset,'total_candidates':count,'items':items,'next_candidate':prev if len(items)==LIMIT and count>LIMIT else None}
def read(rows,args,pins):
 from .backend import Closed
 try:return _read(rows,args,pins)
 except Closed:raise
 except Exception:raise Closed() from None
