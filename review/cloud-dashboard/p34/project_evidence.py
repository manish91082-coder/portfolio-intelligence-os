"""Inert, explicit project-scoped historical evidence reader. No routing or writes."""
import hashlib,math,re
from datetime import datetime,timezone
from .body_page import window as body_window
HASH=re.compile(r'[0-9a-f]{64}\Z')
PAGE=20
MAX_BODY=1048576
FIELDS=('project_id','conversation_id','node_id','author_role','body_sha256','decision_status','decision_sha256','occurrence_sha256','source_pack_sha256','source_shard_sha256','ref_occurrences')
COLUMNS=', '.join('v.'+x for x in FIELDS)
BASE=""" FROM p34_project_evidence.approved_nodes v
 JOIN p34.messages n ON n.conversation_id=v.conversation_id AND n.node_id=v.node_id
  AND n.author_role=v.author_role AND n.body_sha256=v.body_sha256
 JOIN p34.conversations c ON c.conversation_id=v.conversation_id
 WHERE v.project_id=%s """
SEARCH=BASE+""" AND (strpos(lower(coalesce(n.body_text,'')),lower(%s))>0 OR strpos(lower(coalesce(c.title,'')),lower(%s))>0) """
SELECT='SELECT '+COLUMNS+', coalesce(c.title,\'\'), CASE WHEN octet_length(n.body_text)<=1048576 THEN n.body_text ELSE NULL END'
AUTHORITY='Historical approved mapping plus exact source reference; not a current task, factual claim, or execution authority. No global fallback or automatic project routing.'
def project_read(rows,op,args,expected_manifest,source,source_project):
 if expected_manifest is None:
  return {'status':'PROJECT_EVIDENCE_NOT_BOUND','authority':'Approved project mapping is not commissioned. Global search is separate.','execution_authorized':False}
 if rows('SELECT mapping_manifest_sha256,source_archive_sha256,source_project_id FROM p34_project_evidence.manifest WHERE singleton=true')!=[(expected_manifest,source,source_project)]:
  from .backend import Closed
  raise Closed()
 project=args['project_id'];result={'project_id':project,'authority':AUTHORITY,'execution_authorized':False,'mapping_manifest_sha256':expected_manifest}
 def verified(r,include_body):
  row=dict(zip(FIELDS,r[:len(FIELDS)]));title,body=r[len(FIELDS):]
  if row['project_id']!=project or row['decision_status'] not in ('APPROVED_PRIMARY','APPROVED_SECONDARY') or row['author_role']!='user' or any(not isinstance(row[k],str) or not HASH.fullmatch(row[k]) for k in ('body_sha256','decision_sha256','occurrence_sha256','source_pack_sha256','source_shard_sha256')) or type(row['ref_occurrences']) is not int or row['ref_occurrences']<1 or not isinstance(body,str) or len(body.encode())>MAX_BODY or hashlib.sha256(body.encode()).hexdigest()!=row['body_sha256']:
   return None
  row.update(title=title[:240],hash_verified=True,scope='approved_project')
  if include_body:row.update(body_window(body,row['body_sha256'],args))
  return row
 if op=='project_evidence':
  found=rows(SELECT+BASE+' AND v.conversation_id=%s AND v.node_id=%s LIMIT 2',(project,args['conversation_id'],args['node_id']))
  if len(found)!=1:return {**result,'status':'NO_APPROVED_MATCH'}
  if tuple(found[0][1:3])!=(args['conversation_id'],args['node_id']):
   from .backend import Closed
   raise Closed()
  row=verified(found[0],True)
  return {**result,'status':'APPROVED_HISTORICAL_EVIDENCE','evidence':[row]} if row else {**result,'status':'SOURCE_HASH_OR_SIZE_UNVERIFIED','hash_verified':False}
 offset=args['offset']; browse=op=='project_evidence_browse'; timeline=browse and args.get('order')=='conversation_updated_desc'
 match_sql=BASE if browse else SEARCH
 match_params=(project,) if browse else (project,args['q'],args['q'])
 counts=rows('SELECT approved_conversation_mappings FROM p34_project_evidence.approved_mapping_counts WHERE project_id=%s',(project,))
 approved=counts[0][0] if len(counts)==1 else 0
 total,refs=rows('SELECT count(*),coalesce(sum(v.ref_occurrences),0)::bigint'+match_sql,match_params)[0]
 order='c.updated_at DESC NULLS LAST,v.conversation_id,v.node_id' if timeline else 'v.conversation_id,v.node_id'
 found=rows(SELECT+(', c.updated_at' if timeline else '')+match_sql+' ORDER BY '+order+' LIMIT %s OFFSET %s',(*match_params,PAGE,offset))
 items=[]
 for r in found:
  if (v:=verified(r[:-1] if timeline else r,False)) is None:continue
  if timeline:
   stamp=r[-1]
   # Canonical historical export stores conversation update_time as Unix seconds
   # in a double precision column. No unit guessing, coercion or local timezone.
   if stamp is not None and (type(stamp) not in (int,float) or not 946684800<=stamp<4102444800 or not math.isfinite(stamp)):
    from .backend import Closed
    raise Closed()
   v['conversation_updated_at']=datetime.fromtimestamp(stamp,tz=timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z') if stamp is not None else None
  items.append(v)
 return {**result,**({'order':'conversation_updated_desc'} if timeline else {}),'status':'APPROVED_HISTORICAL_MATCHES' if items else 'NO_APPROVED_MATCH',
  'evidence':items,'approved_conversation_mappings':int(approved),'stored_digest_match_candidates':int(total),
  'matching_source_ref_occurrences':int(refs),'page_verified_nodes':len(items),'page_unverified_omitted':len(found)-len(items),
  'offset':offset,'limit':PAGE,'has_more':offset+len(found)<total}
