"""Native PostgreSQL synthetic proof. Requires owned socket set by run-disposable.sh."""
import os,hashlib,sys,psycopg
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from p34.backend import Portfolio,Closed
S='a'*64;M='b'*64;P='synthetic-project-12345678'
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def connect():return psycopg.connect(dbname='portfolio',host=os.environ['PGHOST'],port=os.environ['PGPORT'],user=os.environ['PGUSER'])
def reader():
 c=connect();c.autocommit=True;c.execute('SET SESSION AUTHORIZATION p34_dashboard_reader');c.autocommit=False;return c
def data():
 with connect() as c:
  c.execute("CREATE SCHEMA p34")
  c.execute("CREATE TABLE p34.messages(conversation_id text,node_id text,author_role text,body_text text,body_sha256 text, PRIMARY KEY(conversation_id,node_id))")
  c.execute("CREATE TABLE p34.conversations(conversation_id text PRIMARY KEY,title text,updated_at double precision)")
  c.execute("CREATE TABLE p34.project_registry(project_id text,record jsonb)")
  c.execute("CREATE TABLE p34.import_receipts(id int)")
  c.execute("INSERT INTO p34.project_registry VALUES('P00','{}'),('P01','{}'),('P02','{}')")
  c.execute("CREATE TABLE p34.runtime_identity(singleton boolean PRIMARY KEY,project_id text,source_sha256 text)")
  c.execute("INSERT INTO p34.runtime_identity VALUES(true,%s,%s)",(P,S))
  c.execute(Path(__file__).with_name('schema.review.sql').read_text())
  c.execute("INSERT INTO p34_project_evidence.manifest VALUES(true,%s,%s,%s)",(M,S,P))
  def node(conv,n,text,role='user',stored=None):
   c.execute("INSERT INTO p34.conversations VALUES(%s,%s,EXTRACT(EPOCH FROM now())::double precision) ON CONFLICT DO NOTHING",(conv,'Synthetic '+conv))
   c.execute("INSERT INTO p34.messages VALUES(%s,%s,%s,%s,%s)",(conv,n,role,text,stored or sha(text)))
  def approve(p,conv,state,allow):c.execute("INSERT INTO p34_project_evidence.approvals VALUES(%s,%s,%s,%s,%s)",(p,conv,state,allow,sha(p+conv+state)))
  def ref(p,conv,n,text,occ,role='user',stored=None,review_scope='APPROVED_MAPPING_EVIDENCE',decision=None):
   approved=c.execute('SELECT decision_sha256 FROM p34_project_evidence.approvals WHERE project_id=%s AND conversation_id=%s',(p,conv)).fetchone()
   c.execute("INSERT INTO p34_project_evidence.source_refs VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",(p,conv,n,role,stored or sha(text),sha(occ),sha('pack'+occ),sha('shard'+occ),review_scope,decision or (approved[0] if approved else sha('unmapped'))))
  node('erp','n1','ERP stock ledger');node('erp','n2','crypto strategy hidden in same conversation');approve('P01','erp','APPROVED_PRIMARY',True)
  ref('P01','erp','n1','ERP stock ledger','r1');ref('P01','erp','n1','ERP stock ledger','r2');ref('P01','erp','n2','crypto strategy hidden in same conversation','benchmark-only',review_scope='HISTORICAL_ONLY')
  node('crypto','n1','crypto strategy');approve('P01','crypto','REJECTED',False);approve('P02','crypto','APPROVED_PRIMARY',True)
  ref('P01','crypto','n1','crypto strategy','r3');ref('P02','crypto','n1','crypto strategy','r4')
  for conv,status in [('review','REVIEW_REQUIRED'),('rejected','REJECTED'),('blocked','APPROVED_PRIMARY')]:
   node(conv,'n1','ERP crypto strategy');approve('P01',conv,status,False);ref('P01',conv,'n1','ERP crypto strategy',conv)
  node('unmapped','n1','ERP crypto strategy');ref('P01','unmapped','n1','ERP crypto strategy','unmapped')
  node('secondary','n1','ERP historical note');approve('P01','secondary','APPROVED_SECONDARY',True);ref('P01','secondary','n1','ERP historical note','sec');node('secondary','n2','ERP assistant claim','assistant');ref('P01','secondary','n2','ERP assistant claim','assistant-only','assistant',review_scope='HISTORICAL_ONLY')
  node('corrupt','n1','ERP tampered body',stored=sha('ERP original body'));approve('P01','corrupt','APPROVED_PRIMARY',True);ref('P01','corrupt','n1','ERP original body','bad')
  node('badref','n1','ERP correct body');approve('P01','badref','APPROVED_PRIMARY',True);ref('P01','badref','n1','ERP wrong body','badref')
  node('role','n1','ERP wrong role','assistant');approve('P01','role','APPROVED_PRIMARY',True);ref('P01','role','n1','ERP wrong role','role','user')
  node('wrongdecision','n1','ERP wrong decision');approve('P01','wrongdecision','APPROVED_PRIMARY',True);ref('P01','wrongdecision','n1','ERP wrong decision','wrongdecision',decision=sha('other decision'))
  node('zz-window','000','हिंदी दुर्लभ %_ literal')
  for i in range(1,36):node('zz-window',f'{i:03d}','हिंदी common literal')
  node('zz-window','036','English rare token')
  for i in range(205):node('long-archive',f'n{i:03d}','Synthetic stored message')
  c.execute('CREATE ROLE p34_dashboard_reader NOLOGIN NOINHERIT NOSUPERUSER NOCREATEROLE NOCREATEDB NOREPLICATION NOBYPASSRLS')
  c.execute('GRANT USAGE ON SCHEMA p34,p34_project_evidence TO p34_dashboard_reader')
  c.execute('GRANT SELECT ON p34.messages,p34.conversations,p34.project_registry,p34.import_receipts,p34.runtime_identity,p34_project_evidence.manifest,p34_project_evidence.approved_nodes,p34_project_evidence.approved_mapping_counts TO p34_dashboard_reader')
def main():
 assert psycopg.pq.version()>=160000
 from psycopg.conninfo import make_conninfo,conninfo_to_dict
 opts=conninfo_to_dict(make_conninfo('postgresql://p34_dashboard_reader:synthetic-only@ep-fixture.neon.tech/portfolio?sslmode=verify-full&channel_binding=require',sslrootcert='system'))
 assert opts['sslmode']=='verify-full' and opts['channel_binding']=='require' and opts['sslrootcert']=='system'
 print('PASS libpq version and TLS parameters parsed without network',psycopg.pq.version())
 data();p=Portfolio(reader,S,12,P,M)
 first=p.read('conversation',{'conversation_id':'long-archive'});assert first['stored_nodes']==205 and first['page_nodes']==100 and first['position_end']==100
 two=p.read('conversation',{'conversation_id':'long-archive','cursor':first['next_cursor']});assert two['position_start']==101 and two['position_end']==200 and two['previous_cursor'] is None
 three=p.read('conversation',{'conversation_id':'long-archive','cursor':two['next_cursor']});assert three['page_nodes']==5 and not three['has_more'] and three['previous_cursor']==first['next_cursor']
 assert p.read('conversation',{'conversation_id':'long-archive','cursor':three['previous_cursor']})==two
 assert [x['node_id'] for page in (first,two,three) for x in page['evidence']]==[f'n{i:03d}' for i in range(205)]
 for wrong in ({'conversation_id':'erp','node_id':'n1'},{'conversation_id':'long-archive','node_id':'missing'}):
  try:p.read('conversation',{'conversation_id':'long-archive','cursor':wrong})
  except Closed:pass
  else:raise AssertionError('foreign/missing conversation cursor admitted')
 print('PASS native bounded 205-node same-conversation keyset windows, previous cursor, exact coverage and foreign/missing denial')
 def search(project,q,offset=0):return p.read('project_evidence_search',{'project_id':project,'q':q,'offset':offset})
 def reveal(project,conv,n='n1'):return p.read('project_evidence',{'project_id':project,'conversation_id':conv,'node_id':n})
 coverage=p.read('source_coverage',{});z=coverage['totals'];assert z['canonical_projects']==3 and z['approved_mapping_pairs']==7,z
 assert z['stored_digest_project_nodes']==4 and z['reference_occurrences']==5 and z['hash_verified_project_nodes']==3,z
 assert z['source_conversations']==4 and z['hash_verified_conversations']==3 and z['archive_conversations']>3,z
 assert coverage['items'][0]['project_id']=='P00' and coverage['items'][0]['approved_mapping_pairs']==0 and coverage['items'][0]['hash_verified_project_nodes']==0
 assert Portfolio(reader,S,12,P).read('source_coverage',{})['status']=='SOURCE_COVERAGE_NOT_BOUND'
 print('PASS native source coverage: distinct evidence counts, hash recheck, no inferred membership or raw source result')
 d=search('P01','ERP');assert d['stored_digest_match_candidates']==3 and d['matching_source_ref_occurrences']==4 and d['page_verified_nodes']==2 and d['page_unverified_omitted']==1,d
 assert {r['conversation_id'] for r in d['evidence']}=={'erp','secondary'} and all('body_text' not in r for r in d['evidence'])
 assert {r['ref_occurrences'] for r in d['evidence']}=={1,2}
 browse=p.read('project_evidence_browse',{'project_id':'P01','offset':0});assert {r['conversation_id'] for r in browse['evidence']}=={'erp','secondary'} and all(r['project_id']=='P01' and 'body_text' not in r for r in browse['evidence']),browse
 assert p.read('project_evidence_browse',{'project_id':'P01','offset':20})['page_verified_nodes']==0
 assert Portfolio(reader,S,12,P).read('project_evidence_browse',{'project_id':'P01','offset':0})['status']=='PROJECT_EVIDENCE_NOT_BOUND'
 assert search('P01','crypto strategy')['status']=='NO_APPROVED_MATCH'
 assert search('P02','crypto strategy')['page_verified_nodes']==1
 assert reveal('P01','erp')['evidence'][0]['body_text']=='ERP stock ledger'
 for conv,n in [('erp','n2'),('crypto','n1'),('review','n1'),('rejected','n1'),('blocked','n1'),('unmapped','n1'),('badref','n1'),('role','n1'),('secondary','n2'),('wrongdecision','n1')]:
  assert reveal('P01',conv,n)['status']=='NO_APPROVED_MATCH',(conv,n)
 assert reveal('P01','corrupt')['status']=='SOURCE_HASH_OR_SIZE_UNVERIFIED'
 assert reveal('P02','erp')['status']=='NO_APPROVED_MATCH'
 assert search('P01','ERP',20)['page_verified_nodes']==0
 assert Portfolio(reader,S,12,P).read('project_evidence_search',{'project_id':'P01','q':'ERP','offset':0})['status']=='PROJECT_EVIDENCE_NOT_BOUND'
 for bad in [Portfolio(reader,S,12,P,'c'*64),Portfolio(reader,'d'*64,12,P,M),Portfolio(reader,S,12,'foreign-project-12345678',M)]:
  try:bad.read('project_evidence_search',{'project_id':'P01','q':'ERP','offset':0})
  except Closed:pass
  else:raise AssertionError('foreign source/manifest accepted')
 for sql in ['SELECT * FROM p34_project_evidence.approvals','SELECT * FROM p34_project_evidence.source_refs','UPDATE p34_project_evidence.manifest SET mapping_manifest_sha256=\'x\'']:
  with reader() as c:
   try:c.execute(sql)
   except psycopg.errors.InsufficientPrivilege:c.rollback()
   else:raise AssertionError('raw mapping/write allowed')
 def literal(q,cursor=None):
  return p.read('search',{'q':q,**({'cursor':cursor} if cursor else {})})
 d1=literal('हिंदी');assert len(d1['evidence'])==30 and d1['has_more'] and d1['next_cursor']=={'conversation_id':'zz-window','node_id':'029'} and not d1['search_coverage_complete'],d1
 d2=literal('हिंदी',d1['next_cursor']);assert len(d2['evidence'])==6 and d2['end_of_archive'] and not d2['search_coverage_complete']
 keys=[(x['conversation_id'],x['node_id']) for x in d1['evidence']+d2['evidence']]
 assert len(keys)==36 and len(set(keys))==36 and keys==sorted(keys)
 assert literal('%_')['evidence'][0]['node_id']=='000' and len(literal('%_')['evidence'])==1
 assert literal('ENGLISH RARE')['evidence'][0]['node_id']=='036'
 assert literal('नहीं-मिलेगा')['evidence']==[] and literal('नहीं-मिलेगा')['search_coverage_complete']
 assert literal('common')['has_more']
 print('PASS native case-insensitive literal Hindi/English, literal wildcard, exact 30th cursor no loss or duplicates, rare/no-match status')
 print('PASS native project evidence: distinct approved nodes vs occurrences, explicit hash-verified reveal, no crypto-to-ERP fallback, rejected/review/unmapped/foreign/role/hash/manifest denials, raw tables/write denied, default unbound')
 # Synthetic body growth only after all earlier independent fixture assertions.
 body='अ😀é'*9001;digest=sha(body)
 with connect() as c:
  c.execute('UPDATE p34.messages SET body_text=%s,body_sha256=%s WHERE conversation_id=%s AND node_id=%s',(body,digest,'erp','n1'))
  c.execute('UPDATE p34_project_evidence.source_refs SET body_sha256=%s WHERE conversation_id=%s AND node_id=%s',(digest,'erp','n1'))
 for op in ('evidence','project_evidence'):
  args={'conversation_id':'erp','node_id':'n1',**({'project_id':'P01'} if op=='project_evidence' else {})}
  result=[]
  for offset in (0,16000,32000):
   d=p.read(op,{**args,**({'body_offset':offset,'expected_body_sha256':digest} if offset else {})})
   r=d['evidence'][0] if op=='project_evidence' else d
   assert r['body_offset']==offset and r['body_total']==len(body) and r['hash_verified']
   result.append(r['body_text'])
  assert ''.join(result)==body
  for a in ({**args,'body_offset':1,'expected_body_sha256':digest},{**args,'body_offset':16000,'expected_body_sha256':'f'*64}):
   try:p.read(op,a)
   except Closed:pass
   else:raise AssertionError('invalid body range/hash accepted')
 assert p.read('project_evidence',{'project_id':'P02','conversation_id':'erp','node_id':'n1','body_offset':16000,'expected_body_sha256':digest})['status']=='NO_APPROVED_MATCH'
 print('PASS native same-record Unicode body windows and approved project scope, exact hash and offset denial')
 # Timeline order uses the already granted conversation timestamp (not message time). Explicit synthetic dates with null/ties and 21 candidates, one tamper.
 with connect() as c:
  for i in range(21):
   cid=f'timeline-{i:02d}';body='Fictional timeline node '+str(i);digest=sha(body);decision=sha('P00'+cid);stamp=None if i==0 else datetime.fromisoformat('2026-01-02T04:05:06.123456+05:30' if i in (19,20) else '2026-01-01T00:00:00+00:00').timestamp()
   c.execute('INSERT INTO p34.conversations VALUES(%s,%s,%s)',(cid,'Synthetic '+cid,stamp))
   c.execute('INSERT INTO p34.messages VALUES(%s,%s,%s,%s,%s)',(cid,'n','user',body if i!=18 else 'Tampered fixture',digest))
   c.execute('INSERT INTO p34_project_evidence.approvals VALUES(%s,%s,%s,%s,%s)',('P00',cid,'APPROVED_PRIMARY',True,decision))
   c.execute('INSERT INTO p34_project_evidence.source_refs VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',('P00',cid,'n','user',digest,sha(cid+'occ'),sha(cid+'pack'),sha(cid+'shard'),'APPROVED_MAPPING_EVIDENCE',decision))
 ta={'project_id':'P00','offset':0,'order':'conversation_updated_desc'}
 one=p.read('project_evidence_browse',ta);two=p.read('project_evidence_browse',{**ta,'offset':20})
 assert one['has_more'] and one['page_verified_nodes']==19 and one['page_unverified_omitted']==1 and two['page_verified_nodes']==1 and not two['has_more']
 assert [r['conversation_id'] for r in one['evidence'][:2]]==['timeline-19','timeline-20']
 assert all(r['conversation_updated_at']=='2026-01-01T22:35:06.123456Z' for r in one['evidence'][:2])
 assert two['evidence'][0]['conversation_updated_at'] is None and two['evidence'][0]['conversation_id']=='timeline-00'
 assert len({r['conversation_id'] for r in one['evidence']+two['evidence']})==20 and all('body_text' not in r and r['project_id']=='P00' for r in one['evidence']+two['evidence'])
 assert p.read('project_evidence_browse',ta)==one and p.read('project_evidence_browse',{**ta,'offset':20})==two
 assert 'order' not in p.read('project_evidence_browse',{'project_id':'P00','offset':0}) and all('conversation_updated_at' not in r for r in p.read('project_evidence_browse',{'project_id':'P00','offset':0})['evidence'])
 for op,args in [('project_evidence_browse',{**ta,'order':'raw'}),('project_evidence_browse',{**ta,'offset':1}),('project_evidence_browse',{**ta,'extra':True}),('project_evidence_search',{**ta,'q':'x'}),('project_evidence',{**ta,'conversation_id':'timeline-00','node_id':'n'})]:
  try:p.read(op,args)
  except Closed:pass
  else:raise AssertionError('invalid timeline mode accepted')
 assert Portfolio(reader,S,12,P).read('project_evidence_browse',ta)['status']=='PROJECT_EVIDENCE_NOT_BOUND'
 # Live-schema regression: no datetime fixture conceals float behavior. Invalid verified values fail the entire page; legacy browse rejects no date.
 with reader() as c:
  assert c.execute("SELECT pg_typeof(updated_at)::text FROM p34.conversations WHERE conversation_id='timeline-19'").fetchone()[0]=='double precision'
 for bad in (1767306906123.456,float('nan'),float('inf'),float('-inf'),946684799.0,4102444800.0):
  with connect() as c:c.execute("UPDATE p34.conversations SET updated_at=%s WHERE conversation_id='timeline-19'",(bad,))
  # For negative/out-of-range dates, the invalid candidate may sort onto either page.
  rejected=0
  for off in (0,20):
   try:p.read('project_evidence_browse',{**ta,'offset':off})
   except Closed:rejected+=1
  assert rejected>=1, 'invalid timestamp was not denied'
  assert 'order' not in p.read('project_evidence_browse',{'project_id':'P00','offset':0})
 with connect() as c:c.execute("UPDATE p34.conversations SET updated_at=%s WHERE conversation_id='timeline-19'",(datetime.fromisoformat('2026-01-02T04:05:06.123456+05:30').timestamp(),))
 assert p.read('project_evidence_browse',ta)==one and p.read('project_evidence_browse',{**ta,'offset':20})==two
 print('PASS native timeline exact double precision epoch-seconds schema, UTC/ties/null, reject millis/NaN/Infinity/range, omitted rows, stable paging, legacy untouched')
if __name__=='__main__':main()
