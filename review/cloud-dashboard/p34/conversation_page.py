"""Bounded same-conversation, source-node-order archive paging; no new privilege."""
import re
PAGE=100
HASH=re.compile(r'[0-9a-f]{64}\Z')
FIELDS=('conversation_id','node_id','author_role','body_sha256','title','excerpt')
AUTHORITY='Current stored archive window, ordered by source node identifier rather than chronology. Stored-node counts do not prove original conversation completeness.'
def validate(args):
 from .backend import Closed,exact,string
 if not (exact(args,['conversation_id']) or exact(args,['conversation_id','cursor'])) or not string(args['conversation_id'],200):raise Closed()
 if 'cursor' in args:
  c=args['cursor']
  if not exact(c,['conversation_id','node_id']) or c['conversation_id']!=args['conversation_id'] or not string(c['node_id'],200):raise Closed()
def _read(rows,args):
 from .backend import Closed,string
 validate(args);cid=args['conversation_id'];cursor=args.get('cursor');after=cursor['node_id'] if cursor else None
 base={'conversation_id':cid,'cursor':cursor,'page_limit':PAGE,'authority':AUTHORITY,'execution_authorized':False,'order':'SOURCE_NODE_ID_NOT_CHRONOLOGY'}
 conv=rows('SELECT conversation_id FROM p34.conversations WHERE conversation_id=%s LIMIT 2',(cid,))
 if not conv:
  if cursor:raise Closed()
  return {**base,'status':'CONVERSATION_NOT_FOUND','evidence':[],'stored_nodes':None,'page_nodes':0,'position_start':None,'position_end':None,'has_more':False,'has_previous':False,'next_cursor':None,'previous_cursor':None}
 if conv!=[(cid,)]:raise Closed()
 if after is not None:
  if rows('SELECT node_id FROM p34.messages WHERE conversation_id=%s AND node_id=%s LIMIT 2',(cid,after))!=[(after,)]:raise Closed()
  totals=rows('SELECT count(*),count(*) FILTER (WHERE node_id<=%s) FROM p34.messages WHERE conversation_id=%s',(after,cid))
 else:totals=rows('SELECT count(*),0::bigint FROM p34.messages WHERE conversation_id=%s',(cid,))
 if len(totals)!=1 or len(totals[0])!=2:raise Closed()
 total,before=totals[0]
 if type(total) is not int or type(before) is not int or not 0<=before<=total<=1000000000 or (after is not None and before<1) or (after is None and before!=0):raise Closed()
 sql="""SELECT n.conversation_id,n.node_id,n.author_role,n.body_sha256,coalesce(c.title,''),left(coalesce(n.body_text,''),500)
 FROM p34.messages n JOIN p34.conversations c USING(conversation_id)
 WHERE n.conversation_id=%s"""
 params=(cid,)
 if after is not None:sql+=' AND n.node_id>%s';params+=(after,)
 found=rows(sql+' ORDER BY n.node_id LIMIT 101',params)
 if len(found)!=min(PAGE+1,total-before):raise Closed()
 items=[];seen=set()
 for r in found:
  if len(r)!=6:raise Closed()
  c,n,role,h,title,excerpt=r
  if c!=cid or not string(n,200) or n==after or n in seen or type(role) is not str or type(h) is not str or not HASH.fullmatch(h) or type(title) is not str or type(excerpt) is not str or len(excerpt)>500:raise Closed()
  seen.add(n);items.append(dict(zip(FIELDS,r)))
 page=items[:PAGE];has_more=len(items)>PAGE;previous=None
 if after is not None:
  preceding=rows('SELECT conversation_id,node_id FROM p34.messages WHERE conversation_id=%s AND node_id<=%s ORDER BY node_id DESC LIMIT 101',(cid,after))
  if len(preceding)!=min(PAGE+1,before) or not preceding or preceding[0]!=(cid,after) or any(len(r)!=2 or r[0]!=cid or not string(r[1],200) for r in preceding) or len({r[1] for r in preceding})!=len(preceding):raise Closed()
  if len(preceding)>PAGE:previous={'conversation_id':cid,'node_id':preceding[PAGE][1]}
 return {**base,'status':'CONVERSATION_WINDOW','stored_nodes':total,'page_nodes':len(page),'position_start':before+1 if page else None,'position_end':before+len(page) if page else None,
  'evidence':page,'has_more':has_more,'has_previous':after is not None,'next_cursor':{'conversation_id':cid,'node_id':page[-1]['node_id']} if has_more else None,'previous_cursor':previous}
def read(rows,args):
 from .backend import Closed
 try:return _read(rows,args)
 except Closed:raise
 except Exception:raise Closed() from None
