"""Bounded literal keyset scan. No broader role, index, schema or privilege change."""
PAGE=4096
LIMIT=30
SEARCH_OPS={'search','research','science','patents','economics','hybrid'}
TERMS={'science':('hypothesis','experiment','research'),'patents':('patent','invention','prior art'),'economics':('revenue','economic','business model')}
def literal_page(rows,operation,args):
 q=args['q'];cursor=args.get('cursor');params=[]
 # Filter first on exact existing PK, then materialize a bounded slice before expensive body text predicates.
 where=''
 if cursor is not None:
  where='WHERE (conversation_id,node_id)>(%s,%s)'
  params.extend((cursor['conversation_id'],cursor['node_id']))
 params.extend((q,q));category=''
 if operation in TERMS:
  category=" AND (strpos(lower(coalesce(n.body_text,'')),%s)>0 OR strpos(lower(coalesce(n.body_text,'')),%s)>0 OR strpos(lower(coalesce(n.body_text,'')),%s)>0)"
  params.extend(TERMS[operation])
 sql=f"""WITH page AS MATERIALIZED (
 SELECT conversation_id,node_id,author_role,body_sha256,body_text
 FROM p34.messages {where}
 ORDER BY conversation_id,node_id LIMIT {PAGE}
 ), numbered AS MATERIALIZED (
 SELECT page.*,row_number() OVER(ORDER BY conversation_id,node_id) AS seq FROM page
 ), matched AS MATERIALIZED (
 SELECT n.seq,n.conversation_id,n.node_id,n.author_role,n.body_sha256,
 coalesce(c.title,'') AS title,left(coalesce(n.body_text,''),500) AS excerpt
 FROM numbered n JOIN p34.conversations c USING(conversation_id)
 WHERE (strpos(lower(coalesce(n.body_text,'')),lower(%s))>0 OR strpos(lower(coalesce(c.title,'')),lower(%s))>0){category}
 ORDER BY n.seq LIMIT {LIMIT+1}
 ), stats AS (
 SELECT (SELECT count(*) FROM numbered) AS page_count,(SELECT count(*) FROM matched) AS match_count
 ), boundary AS (
 SELECT page_count,match_count,CASE WHEN match_count>{LIMIT} THEN
  (SELECT seq FROM matched ORDER BY seq LIMIT 1 OFFSET {LIMIT-1})
 ELSE page_count END AS scanned_count FROM stats
 ), last_key AS (
 SELECT n.conversation_id,n.node_id FROM numbered n CROSS JOIN boundary b WHERE n.seq=b.scanned_count
 )
 SELECT m.conversation_id,m.node_id,m.author_role,m.body_sha256,m.title,m.excerpt,
 b.scanned_count,b.page_count,b.match_count,k.conversation_id,k.node_id
 FROM boundary b LEFT JOIN last_key k ON true LEFT JOIN matched m ON m.seq<=b.scanned_count
 ORDER BY m.seq"""
 got=rows(sql,tuple(params))
 from .backend import Closed
 if not got:raise Closed()
 scanned,page_count,match_count,last_conv,last_node=got[0][6:]
 if any(r[6:]!=got[0][6:] for r in got) or not all(type(x) is int for x in (scanned,page_count,match_count)) or not 0<=scanned<=page_count<=PAGE or not 0<=match_count<=LIMIT+1:raise Closed()
 items=[dict(zip(('conversation_id','node_id','author_role','body_sha256','title','excerpt'),r[:6])) for r in got if r[0] is not None]
 if len(items)!=min(match_count,LIMIT) or (scanned>0 and (not isinstance(last_conv,str) or not isinstance(last_node,str))) or (scanned==0 and (last_conv is not None or last_node is not None)):raise Closed()
 more=match_count>LIMIT or page_count==PAGE
 if more and not scanned:raise Closed()
 return {'status':'LITERAL_MATCHES' if items else ('NO_MATCH_IN_THIS_WINDOW' if more else 'NO_MATCH_IN_THIS_FINAL_WINDOW'),
 'evidence':items,'scanned_nodes':scanned,'page_limit':PAGE,'match_limit':LIMIT,
 'has_more':more,'end_of_archive':not more,'search_coverage_complete':not more and cursor is None,'coverage_scope':'CURRENT_WINDOW_ONLY','next_cursor':{'conversation_id':last_conv,'node_id':last_node} if more else None,
 'search_method':'CASE_INSENSITIVE_LITERAL_BODY_OR_TITLE_KEYSET','search_order':'conversation_id,node_id (not chronology)',
 'authority':'Historical literal search of bounded imported archive windows; continue to exhaust this query. Not verified conclusions or AI execution.','execution_authorized':False}
