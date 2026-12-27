"""Aggregate evidence coverage from the existing canonical read-only base grant."""
LIMIT=500
COUNTS=('stored_digest_project_nodes','reference_occurrences','source_conversations','hash_verified_project_nodes','hash_verified_conversations')
SQL="""WITH candidates AS MATERIALIZED (
 SELECT project_id,conversation_id,node_id,author_role,body_sha256,ref_occurrences
 FROM p34_project_evidence.approved_nodes LIMIT 501
), checked AS MATERIALIZED (
 SELECT v.project_id,v.conversation_id,v.node_id,v.ref_occurrences,
 CASE WHEN (SELECT count(*) FROM candidates)<=500
  AND c.conversation_id IS NOT NULL AND v.author_role='user' AND n.author_role=v.author_role
  AND n.body_sha256=v.body_sha256 AND octet_length(n.body_text)<=1048576
 THEN encode(sha256(convert_to(n.body_text,'UTF8')),'hex')=v.body_sha256 ELSE false END IS TRUE AS verified
 FROM candidates v
 LEFT JOIN p34.messages n ON (n.conversation_id,n.node_id)=(v.conversation_id,v.node_id)
 LEFT JOIN p34.conversations c ON c.conversation_id=v.conversation_id
)
SELECT project_id,count(*),coalesce(sum(ref_occurrences),0)::bigint,count(DISTINCT conversation_id),
 count(*) FILTER(WHERE verified),count(DISTINCT conversation_id) FILTER(WHERE verified),
 count(DISTINCT (project_id,conversation_id,node_id))
 FROM checked GROUP BY GROUPING SETS ((project_id),())"""
AUTHORITY='Historical evidence coverage only. Mapping counts are approved project-conversation pairs, not distinct conversations. No evidence in this reviewed mapping does not prove the source is missing or the conversation is unassigned.'
def read(rows,expected,source,source_project):
 from .backend import Closed,PROJECT
 base={'scope':'approved_source_coverage','authority':AUTHORITY,'execution_authorized':False}
 if expected is None:return {**base,'status':'SOURCE_COVERAGE_NOT_BOUND','items':[],'totals':None}
 try:
  if rows('SELECT mapping_manifest_sha256,source_archive_sha256,source_project_id FROM p34_project_evidence.manifest WHERE singleton=true')!=[(expected,source,source_project)]:raise Closed()
  projects=rows('SELECT project_id FROM p34.project_registry ORDER BY project_id LIMIT 36')
  ids=[]
  for record in projects:
   if len(record)!=1 or type(record[0]) is not str or not PROJECT.fullmatch(record[0]) or record[0] in ids:raise Closed()
   ids.append(record[0])
  if not 1<=len(ids)<=35:raise Closed()
  totals=rows('SELECT count(*) FROM p34.conversations')
  if len(totals)!=1 or len(totals[0])!=1 or type(totals[0][0]) is not int or not 0<=totals[0][0]<=1000000:raise Closed()
  archive=totals[0][0]
  maps={}
  for record in rows('SELECT project_id,approved_conversation_mappings FROM p34_project_evidence.approved_mapping_counts ORDER BY project_id LIMIT 36'):
   if len(record)!=2:raise Closed()
   p,n=record
   if p not in ids or p in maps or type(n) is not int or not 1<=n<=archive:raise Closed()
   maps[p]=n
  parts={};all_counts=None
  for record in rows(SQL):
   if len(record)!=7:raise Closed()
   p,n,refs,conv,verified,verified_conv,unique=record
   if any(type(x) is not int or x<0 for x in (n,refs,conv,verified,verified_conv,unique)) or n>LIMIT or n!=unique or not n<=refs<=1000000 or not verified_conv<=verified<=n or not verified_conv<=conv<=min(n,archive):raise Closed()
   if p is None:
    if all_counts is not None:raise Closed()
    all_counts=dict(zip(COUNTS,record[1:6]))
   else:
    if p not in ids or p in parts or conv>maps.get(p,0):raise Closed()
    parts[p]=dict(zip(COUNTS,record[1:6]))
  if all_counts is None:raise Closed()
  if any(all_counts[k]!=sum(x[k] for x in parts.values()) for k in ('stored_digest_project_nodes','reference_occurrences','hash_verified_project_nodes')):raise Closed()
  if any(not max((x[k] for x in parts.values()),default=0)<=all_counts[k]<=sum(x[k] for x in parts.values()) for k in ('source_conversations','hash_verified_conversations')):raise Closed()
  items=[{'project_id':p,'approved_mapping_pairs':maps.get(p,0),**parts.get(p,{k:0 for k in COUNTS})} for p in ids]
  totals={'archive_conversations':archive,'canonical_projects':len(ids),'approved_mapping_pairs':sum(maps.values()),'projects_with_hash_verified_sources':sum(x['hash_verified_project_nodes']>0 for x in items),**all_counts}
  return {**base,'status':'SOURCE_COVERAGE_REVIEWED','mapping_manifest_sha256':expected,'items':items,'totals':totals,'candidate_limit':LIMIT}
 except Closed:raise
 except Exception:raise Closed() from None
