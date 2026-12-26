"""Bounded read-only historical candidate metadata; dormant unless explicitly injected."""
import re,datetime
from .project_evidence import HASH
ID=re.compile(r'[A-Za-z0-9_:-]{1,100}\Z')
PAGE=20
OPS={'candidate_review_list','candidate_review_detail'}
FIELDS=('project_id','candidate_id','kind','title','review_state','evidence_id','conversation_id','node_id','body_sha256','occurrence_sha256','decision_sha256','source_pack_sha256','source_shard_sha256','span_start','span_length','excerpt_sha256','source_class','observed_at')
AUTHORITY='Historical candidate only; not an approved decision, active task, factual claim or execution authority. Current task status is unknown.'
SELECT="""SELECT q.project_id,q.id,q.kind,q.title,q.review_state,q.evidence_id,
 e.conversation_id,e.node_id,e.body_sha256,e.occurrence_sha256,e.decision_sha256,e.source_pack_sha256,e.source_shard_sha256,
 e.span_start,e.span_length,e.excerpt_sha256,e.source_class,e.observed_at
 FROM p34_intelligence.v_review_queue q JOIN p34_intelligence.v_evidence e
 ON q.project_id=e.project_id AND q.evidence_id=e.id
 WHERE q.project_id=%s AND q.kind=%s AND q.review_state='CANDIDATE'"""
def validate(op,args,project_re):
 from .backend import Closed
 keys={'project_id','kind','offset'} if op=='candidate_review_list' else {'project_id','kind','candidate_id'}
 if set(args)!=keys or not isinstance(args['project_id'],str) or not project_re.fullmatch(args['project_id']) or args['kind'] not in ('DECISION','TASK'):raise Closed()
 if op=='candidate_review_list':
  if type(args['offset']) is not int or not 0<=args['offset']<=100000:raise Closed()
 elif not isinstance(args['candidate_id'],str) or not ID.fullmatch(args['candidate_id']):raise Closed()
def review_read(rows,op,args,projection,mapping,source,source_project):
 from .backend import Closed
 base={'project_id':args['project_id'],'kind':args['kind'],'authority':AUTHORITY,'execution_authorized':False,'approval_authorized':False,'current_status':'UNKNOWN','disposition':'PENDING'}
 if projection is None or mapping is None:return {**base,'status':'CANDIDATE_REVIEW_NOT_BOUND','items':[]}
 manifest=rows('SELECT source_project_id,source_archive_sha256,mapping_manifest_sha256,model_version,as_of,projection_sha256 FROM p34_intelligence.v_manifest WHERE singleton=true')
 if len(manifest)!=1 or len(manifest[0])!=6:raise Closed()
 prj,src,m,model,as_of,digest=manifest[0]
 if (prj,src,m,model,digest)!=(source_project,source,mapping,'p34-typed-v1',projection) or not isinstance(as_of,datetime.datetime) or as_of.utcoffset() is None:raise Closed()
 def convert(r):
  if len(r)!=len(FIELDS):raise Closed()
  d=dict(zip(FIELDS,r));p,k=args['project_id'],args['kind']
  if d['project_id']!=p or d['kind']!=k or d['review_state']!='CANDIDATE' or not all(isinstance(d[x],str) and ID.fullmatch(d[x]) for x in ('candidate_id','evidence_id')):raise Closed()
  if not isinstance(d['title'],str) or not 1<=len(d['title'])<=240 or any(not isinstance(d[x],str) or not 1<=len(d[x])<=200 or any(ord(c)<32 for c in d[x]) for x in ('conversation_id','node_id')):raise Closed()
  if any(not isinstance(d[x],str) or not HASH.fullmatch(d[x]) for x in ('body_sha256','occurrence_sha256','decision_sha256','source_pack_sha256','source_shard_sha256','excerpt_sha256')):raise Closed()
  if type(d['span_start']) is not int or d['span_start']<1 or type(d['span_length']) is not int or not 1<=d['span_length']<=16000 or d['source_class'] not in ('OWNER_STATEMENT','HISTORICAL_REPORT','VERIFIED_OBSERVATION','MODEL_INFERENCE'):raise Closed()
  stamp=d['observed_at']
  if not isinstance(stamp,datetime.datetime) or stamp.utcoffset() is None or stamp>as_of:raise Closed()
  d.update(observed_at=stamp.isoformat(),scope='historical_candidate',current_status='UNKNOWN',disposition='PENDING',execution_authorized=False,approval_authorized=False)
  return d
 if op=='candidate_review_detail':
  found=rows(SELECT+' AND q.id=%s LIMIT 2',(args['project_id'],args['kind'],args['candidate_id']))
  if len(found)>1:raise Closed()
  if not found:return {**base,'status':'NO_HISTORICAL_CANDIDATE','items':[]}
  d=convert(found[0])
  if d['candidate_id']!=args['candidate_id']:raise Closed()
  return {**base,'status':'HISTORICAL_CANDIDATE_DETAIL','items':[d],'projection_as_of':as_of.isoformat()}
 found=rows(SELECT+' ORDER BY q.id LIMIT %s OFFSET %s',(args['project_id'],args['kind'],PAGE+1,args['offset']))
 if len(found)>PAGE+1:raise Closed()
 items=[convert(r) for r in found]
 if len({x['candidate_id'] for x in items})!=len(items):raise Closed()
 return {**base,'status':'HISTORICAL_CANDIDATES' if items else 'NO_HISTORICAL_CANDIDATE','items':items[:PAGE],'offset':args['offset'],'limit':PAGE,'has_more':len(items)>PAGE,'projection_as_of':as_of.isoformat()}
