"""Separately bound, metadata-only historical explorer. No hosted configuration or writes."""
import hashlib,datetime,re
from .project_evidence import HASH
OPS={'typed_graph','attachment_summary','attachment_page','increment_summary','increment_page'}
PAGE=20
CID=re.compile(r'[0-9a-f-]{36}\Z')
ID=re.compile(r'[A-Za-z0-9_:-]{1,100}\Z')
TYPED_EDGES={'BELONGS_TO','HAS_EVIDENCE','SUPPORTS','CONTRADICTS','SUPERSEDES','DEPENDS_ON','RELATED_TO','REQUIRES_REVIEW'}
KINDS={'PROJECT','TOPIC','CONVERSATION','EVIDENCE','CLAIM','DECISION','TASK','RESOURCE'}
PREFIX={'JPEG','PNG','WEBP','PDF','ZIP_CONTAINER','RAR','ISO_BMFF','WAV','UTF8_BOM_PREFIX','UTF8_LIKE_PREFIX','UNKNOWN'}
def check(op,a,project):
 from .backend import Closed,string
 keys={'typed_graph':{'project_id','offset'},'attachment_summary':set(),'attachment_page':{'conversation_id','after_sha'},'increment_summary':set(),'increment_page':{'conversation_id','after_message','after_version'}}
 if set(a)!=keys[op]:raise Closed()
 if op=='typed_graph':
  if not isinstance(a['project_id'],str) or not project.fullmatch(a['project_id']) or type(a['offset']) is not int or not 0<=a['offset']<=100000:raise Closed()
 if op in {'attachment_page','increment_page'} and not string(a['conversation_id'],200):raise Closed()
 if op=='attachment_page' and a['after_sha'] is not None and not _hash(a['after_sha']):raise Closed()
 if op=='increment_page':
  if not CID.fullmatch(a['conversation_id']) or (a['after_message'] is None)!=(a['after_version'] is None):raise Closed()
  if a['after_message'] is not None and (not string(a['after_message'],200) or not _hash(a['after_version'])):raise Closed()
def _hash(x):return isinstance(x,str) and bool(HASH.fullmatch(x))
def _count(x):
 from .backend import Closed
 if type(x) is not int or x<0:raise Closed()
 return x
def _counts(row,keys):
 from .backend import Closed
 if len(row)!=len(keys):raise Closed()
 return {k:_count(x) for k,x in zip(keys,row)}
def read(rows,op,a,projection,mapping,source,source_project,attachment,increment):
 from .backend import Closed
 if op=='typed_graph':
  base={'project_id':a['project_id'],'authority':'Historical reviewed typed relationships only; no active task, truth or execution authority. Cross-project edges are excluded.','execution_authorized':False}
  if projection is None or mapping is None:return {**base,'status':'TYPED_GRAPH_NOT_BOUND','items':[]}
  raw=rows('SELECT source_project_id,source_archive_sha256,mapping_manifest_sha256,model_version,as_of,projection_sha256 FROM p34_intelligence.v_manifest WHERE singleton=true')
  if len(raw)!=1 or len(raw[0])!=6:raise Closed()
  p,s,m,model,at,digest=raw[0]
  if (p,s,m,model,digest)!=(source_project,source,mapping,'p34-typed-v1',projection) or not isinstance(at,datetime.datetime) or at.utcoffset() is None:raise Closed()
  fields=('project_id','from_id','from_kind','from_title','to_project_id','to_id','to_kind','to_title','edge_kind','evidence_id','conversation_id','node_id','body_sha256','observed_at')
  sql="""SELECT e.project_id,e.from_id,l.kind,l.title,e.to_project_id,e.to_id,r.kind,r.title,e.kind,e.evidence_id,s.conversation_id,s.node_id,s.body_sha256,s.observed_at
 FROM p34_intelligence.v_edges e
 JOIN p34_intelligence.v_entities l ON (l.project_id,l.id)=(e.project_id,e.from_id)
 JOIN p34_intelligence.v_entities r ON (r.project_id,r.id)=(e.to_project_id,e.to_id)
 JOIN p34_intelligence.v_evidence s ON (s.project_id,s.id)=(e.project_id,e.evidence_id)
 WHERE e.project_id=%s AND e.to_project_id=%s AND e.review_state='REVIEWED'
 ORDER BY e.from_id,e.to_id,e.kind LIMIT %s OFFSET %s"""
  found=rows(sql,(a['project_id'],a['project_id'],PAGE+1,a['offset']));items=[]
  if len(found)>PAGE+1:raise Closed()
  seen=set()
  for row in found:
   if len(row)!=len(fields):raise Closed()
   v=dict(zip(fields,row));k=(v['from_id'],v['to_id'],v['edge_kind']);stamp=v['observed_at']
   if v['project_id']!=a['project_id'] or v['to_project_id']!=a['project_id'] or k in seen or v['edge_kind'] not in TYPED_EDGES or v['from_kind'] not in KINDS or v['to_kind'] not in KINDS or not all(isinstance(v[x],str) and ID.fullmatch(v[x]) for x in ('from_id','to_id','evidence_id')) or not all(isinstance(v[x],str) and 1<=len(v[x])<=240 for x in ('from_title','to_title','conversation_id','node_id')) or not _hash(v['body_sha256']) or not isinstance(stamp,datetime.datetime) or stamp.utcoffset() is None or stamp>at:raise Closed()
   seen.add(k);v.update(observed_at=stamp.isoformat(),scope='reviewed_typed_edge',execution_authorized=False);items.append(v)
  return {**base,'status':'REVIEWED_TYPED_EDGES' if items else 'NO_REVIEWED_TYPED_EDGES','items':items[:PAGE],'offset':a['offset'],'limit':PAGE,'has_more':len(items)>PAGE,'projection_as_of':at.isoformat()}
 if op.startswith('attachment_'):
  base={'authority':'Historical attachment metadata only; no file content, locator, download, or project assignment.','execution_authorized':False,'scope':'conversation_attachment_metadata'}
  if op=='attachment_page':base.update(conversation_id=a['conversation_id'])
  if attachment is None:return {**base,'status':'ATTACHMENT_METADATA_NOT_BOUND','items':[]}
  summary=rows('SELECT * FROM p34_attachment_review.reader_summary(%s::p34_attachment_review.digest)',(attachment,))
  if len(summary)!=1:return {**base,'status':'ATTACHMENT_METADATA_NOT_BOUND','items':[]}
  counts=_counts(summary[0],('blobs','locators','library_rows','library_unmatched','exact_refs','unresolved_refs','conflict_refs'))
  if op=='attachment_summary':return {**base,'status':'ATTACHMENT_METADATA_SUMMARY','counts':counts}
  # Exact original conversation identity: no raw hash/asset lookup accepted from the browser.
  if rows('SELECT conversation_id FROM p34.conversations WHERE conversation_id=%s LIMIT 2',(a['conversation_id'],))!=[(a['conversation_id'],)]:return {**base,'status':'NO_ATTACHMENT_METADATA','items':[]}
  c=hashlib.sha256(a['conversation_id'].encode()).hexdigest()
  found=rows('SELECT * FROM p34_attachment_review.reader_conversation_page(%s::p34_attachment_review.digest,%s::p34_attachment_review.digest,%s::p34_attachment_review.digest,%s)',(attachment,c,a['after_sha'],PAGE+1))
  items=[];prev=a['after_sha'] or ''
  if len(found)>PAGE+1:raise Closed()
  for r,state,prefix,b in found:
   if not _hash(r) or r<=prev or state not in ('EXACT_LOCATOR','UNRESOLVED','CONFLICT') or (state=='EXACT_LOCATOR' and (prefix not in PREFIX or type(b) is not int or b<0)) or (state!='EXACT_LOCATOR' and (prefix is not None or b is not None)):raise Closed()
   prev=r;items.append({'ref_sha':r,'link_state':state,'prefix_kind':prefix,'bytes':b})
  return {**base,'status':'ATTACHMENT_METADATA_PAGE' if items else 'NO_ATTACHMENT_METADATA','items':items[:PAGE],'has_more':len(items)>PAGE,'next_sha':items[PAGE-1]['ref_sha'] if len(items)>PAGE else None}
 base={'authority':'Historical increment 001 connector-visible metadata only; no snippets, bodies, raw file, automatic project mapping or v2 search.','execution_authorized':False,'scope':'increment_001_metadata','v2_reader_status':'NOT_BOUND'}
 if op=='increment_page':base.update(conversation_id=a['conversation_id'])
 if increment is None:return {**base,'status':'INCREMENT_METADATA_NOT_BOUND','items':[]}
 summary=rows('SELECT * FROM p34_increment.reader_metadata_summary(%s)',(increment,))
 if len(summary)!=1:return {**base,'status':'INCREMENT_METADATA_NOT_BOUND','items':[]}
 counts=_counts(summary[0],('captures','stable_messages','visible_versions','truncated_versions'))
 if op=='increment_summary':return {**base,'status':'INCREMENT_METADATA_SUMMARY','counts':counts}
 found=rows('SELECT * FROM p34_increment.reader_metadata_page(%s,%s,%s,%s,%s)',(increment,a['conversation_id'],a['after_message'],a['after_version'],PAGE+1))
 if len(found)>PAGE+1:raise Closed()
 items=[];prev=(a['after_message'] or '',a['after_version'] or '')
 for mid,ver,role,stamp,representation,truncated,b in found:
  if not isinstance(mid,str) or not 1<=len(mid)<=200 or not _hash(ver) or (mid,ver)<=prev or role not in ('user','assistant') or type(stamp) is not int or stamp<0 or representation!='CONNECTOR_VISIBLE_TEXT' or type(truncated) is not bool or type(b) is not int or b<0:raise Closed()
  prev=(mid,ver);items.append(dict(message_id=mid,observed_version_sha256=ver,author_role=role,source_created_at_ms=stamp,representation=representation,connector_truncated=truncated,body_utf8_bytes=b))
 return {**base,'status':'INCREMENT_METADATA_PAGE' if items else 'NO_INCREMENT_METADATA','items':items[:PAGE],'has_more':len(items)>PAGE,'next_cursor':{'after_message':items[PAGE-1]['message_id'],'after_version':items[PAGE-1]['observed_version_sha256']} if len(items)>PAGE else None}
