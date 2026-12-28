"""Actual headless browser with intercepted synthetic responses; no external I/O."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,os,sys
# Shared synthetic fixture imports the reviewed local p34 package; never use global site data.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
ROOT=Path(__file__).resolve().parents[1]/'public';SITE='https://p34-fixture.invalid'
def run(browser,width):
 context=browser.new_context(viewport={'width':width,'height':900},service_workers='block'); state={'signed':False,'ops':[],'unexpected':[],'project_requests':[],'auth_actions':[],'otp_sent':False}; errors=[]
 def route(r):
  url=r.request.url
  if not url.startswith(SITE+'/'):state['unexpected'].append(url);r.abort();return
  path=url.removeprefix(SITE)
  if path=='/api/portfolio':
   b=r.request.post_data_json;a=b['action'];op=b.get('operation')
   state['auth_actions'].append(a)
   if a=='signin-code-send':
    assert b=={'action':a,'email':'owner@example.test'};state['otp_sent']=True;d={'status':'SIGNIN_CODE_REQUEST_ACCEPTED'}
   elif a=='signin-code-confirm':
    assert state['otp_sent'] and b=={'action':a,'email':'owner@example.test','otp':'987654'};state['signed']=True;d={'status':'AUTHENTICATED'}
   elif a=='login':state['signed']=True;d={'status':'AUTHENTICATED'}
   elif a=='logout':state['signed']=False;d={'status':'SIGNED_OUT'}
   elif not state['signed']:r.fulfill(status=401,json={'status':'AUTHENTICATION_REQUIRED'});return
   elif a=='session':d={'status':'AUTHENTICATED'}
   elif op:
    state['ops'].append(op)
    if op=='summary':d={'messages':2,'target_messages':4,'conversations':1,'projects':1,'import_batches':1,'migration_verified_complete':False,'remaining_estimate':2,'count_target_reached':False,'counts_only':True,'count_scope':'CURRENT_READER_DB','independent_reconciliation':'NOT_BOUND_IN_RUNTIME','status':'PARTIAL_OR_COUNT_MISMATCH_RECONCILIATION_REQUIRED'}
    elif op=='project_control_center':
     from test_control_center import fixture
     d={'scope':'owner_reviewed_project_control_center','status':'CONTROL_CENTER_REVIEWED_SNAPSHOT' if state.get('control_bound') else 'CONTROL_CENTER_NOT_BOUND','execution_authorized':False,'approval_authorized':False,'manifest':fixture() if state.get('control_bound') else None,'manifest_sha256':'b'*64 if state.get('control_bound') else None}
     if state.get('control_unavailable'):d.update(status='CONTROL_CENTER_UNAVAILABLE',manifest=None,manifest_sha256=None,admission_reason='HASH_MISMATCH')
     if state.get('control_pending'):d.update(status='CONTROL_CENTER_PENDING',manifest=None,manifest_sha256=None)
    elif op in ('projects','context','decisions','tasks','graph'):
     d={'items':[{'project_id':'P34','name':'Synthetic Project','status':'PARTIAL','cluster':'Knowledge','next_action':'Recorded next action','source_confidence':'Historical confidence','governance_note':'Review required'}],'authority':'Synthetic historical registry only','execution_authorized':False}
     if op=='projects':d['items'].append({'project_id':'P32','name':'Other synthetic','status':'REVIEW','cluster':'Commerce'})
    elif op=='source_coverage':
     assert b['args']=={}
     base={'scope':'approved_source_coverage','execution_authorized':False}
     if state.get('coverage_mode')=='overlap':
      k={'stored_digest_project_nodes':3,'reference_occurrences':3,'source_conversations':2,'hash_verified_project_nodes':3,'hash_verified_conversations':2}
      d={**base,'status':'SOURCE_COVERAGE_REVIEWED','mapping_manifest_sha256':'c'*64,'candidate_limit':500,'items':[{'project_id':p,'approved_mapping_pairs':2,**k} for p in ('P34','P32')],'totals':{'archive_conversations':5,'canonical_projects':2,'approved_mapping_pairs':4,'projects_with_hash_verified_sources':2,'stored_digest_project_nodes':6,'reference_occurrences':6,'source_conversations':3,'hash_verified_project_nodes':6,'hash_verified_conversations':3}}
     elif not state.get('coverage_mode'):d={**base,'status':'SOURCE_COVERAGE_NOT_BOUND','items':[],'totals':None}
     else:
      k={'stored_digest_project_nodes':2,'reference_occurrences':3,'source_conversations':2,'hash_verified_project_nodes':0 if state['coverage_mode']=='ref-nohash' else 1,'hash_verified_conversations':0 if state['coverage_mode']=='ref-nohash' else 1}
      d={**base,'status':'SOURCE_COVERAGE_REVIEWED','mapping_manifest_sha256':('b' if state['coverage_mode'] in ('ref-link','ref-nohash') else 'a')*64,'candidate_limit':500,'items':[{'project_id':'P99' if state['coverage_mode']=='foreign' else 'P34','approved_mapping_pairs':3,**k}],'totals':{'archive_conversations':5,'canonical_projects':1,'approved_mapping_pairs':3,'projects_with_hash_verified_sources':0 if state['coverage_mode']=='ref-nohash' else 1,**k}}
      if state['coverage_mode'] in ('home','ref-link','ref-nohash'):
       d['items'].append({'project_id':'P32','approved_mapping_pairs':0,**{key:0 for key in k}});d['totals']['canonical_projects']=2
    elif op=='source_associations':
     assert b['args']=={}
     base={'scope':'historical_source_association_review','review_state':'SOURCE_ASSOCIATION_REVIEW_ONLY','authority':'NONE','active':False,'allows_assignment':False,'execution_authorized':False,'after_candidate':None}
     if not state.get('association_mode'):d={**base,'status':'SOURCE_ASSOCIATION_NOT_BOUND','items':[],'total_candidates':None,'next_candidate':None}
     else:
      items=[{'candidate_id':str(i+1)*64,'candidate_record_sha':'3'*64,'target_kind':'DORMANT_INDEX_WORKSTREAM' if flat else 'ORIGINAL_CANONICAL_REGISTRY','target_id':'W-FIXTURE' if flat else 'P01','source_mode':'FLAT_VISIBLE' if flat else 'RAW_PAGE','capture_sha':'4'*64,'manifest_sha':'5'*64,'body_sha':'6'*64,'byte_size':12,'evidence_rule':'OVERLAY_FLAT_VISIBLE_DIRECTIVE' if flat else 'ORIGINAL_RAW_PAGE_DIRECTIVE','source_ordinal':0 if flat else None,'source_file_sha':'7'*64 if flat else None,'page_no':None if flat else 1,'fragment_ordinal':None if flat else 0,'start_offset':None if flat else 0,'end_offset':None if flat else 8,'page_sha':None if flat else '8'*64,'chunk_sha':None if flat else '9'*64,'direct_naming_scope':'CURRENT_OWNER_NAMED_CAPTURE_REVIEW_ONLY','historical_scope':'EXACT_COMPLETE_USER_ROLE_PATTERN_REVIEW_ONLY','review_state':'CANDIDATE','authority':'NONE','active':False,'allows_assignment':False} for i,flat in enumerate([False,True])]
      if state['association_mode']=='foreign':items[0]['target_id']='W-FOREIGN'
      d={**base,'status':'SOURCE_ASSOCIATION_CANDIDATES','version':1,'source_manifest_sha':'a'*64,'rowset_sha':'b'*64,'total_candidates':2,'items':items,'next_candidate':None}
    elif op=='overlay_workstreams':
     args=b['args'];assert args in ({},{'after_row':21})
     base={'scope':'additional_indexed_workstreams','cohort':'INDEX_WORKSTREAM_CANDIDATE','active':False,'allows_conversation_assignment':False,'execution_authorized':False,'after_row':args.get('after_row')}
     if not state.get('overlay_mode'):d={**base,'status':'WORKSTREAM_OVERLAY_NOT_BOUND','items':[],'total_workstreams':None,'next_row':None}
     else:
      ns=[22] if args else list(range(2,22))
      d={**base,'status':'WORKSTREAM_OVERLAY_REVIEWED','version':1,'source_modified_at':'2026-01-01T00:00:00Z','snapshot_sha':'1'*64,'index_manifest_sha':'2'*64,'rowset_sha':'3'*64,'total_workstreams':21,'next_row':None if args else 21,'items':[{'workstream_id':f'W-{n}','workstream_name':f'Synthetic workstream {n}','index_backup_status':'FOLDER_READY_BACKUP_PENDING','index_artifact_rows':0,'index_restore_status':'NOT_TESTED','index_last_checked':'2026-01-01','source_row':n,'source_range':f"'Project Index'!A{n}:L{n}",'source_row_sha':'a'*64,'review_state':'INDEX_WORKSTREAM_CANDIDATE','active':False,'allows_conversation_assignment':False} for n in ns]}
      if state['overlay_mode']=='foreign':d['items'][0].update(workstream_id='P32',workstream_name='FOREIGN SENTINEL')
    elif op=='typed_graph':
     a=b['args'];assert a['project_id']=='P34'
     d={'project_id':'P34','execution_authorized':False,'status':'REVIEWED_TYPED_EDGES','projection_as_of':'2026-01-01','offset':a['offset'],'limit':20,'has_more':False,'items':[{'project_id':'P34','to_project_id':'P34','scope':'reviewed_typed_edge','execution_authorized':False,'from_title':'Synthetic project','from_kind':'PROJECT','to_title':'Synthetic conversation','to_kind':'CONVERSATION','edge_kind':'BELONGS_TO','evidence_id':'fixture-evidence','conversation_id':'c','node_id':'project-node','body_sha256':'a'*64,'observed_at':'2026-01-01'}]}
    elif op=='capture_status':d={'scope':'increment_capture_status','status':'CAPTURE_STATUS_NOT_BOUND','execution_authorized':False,'body_access_authorized':False,'items':[{'generation':g,'state':'UNKNOWN_NOT_BOUND','counts':None,'capture_sha':None,'rowset_sha':None,'admission_state':'UNKNOWN_NOT_BOUND'} for g in ('V2','V3')]}
    elif op=='attachment_summary':d={'scope':'conversation_attachment_metadata','execution_authorized':False,'status':'ATTACHMENT_METADATA_SUMMARY','counts':{'blobs':1,'locators':1,'library_rows':2,'library_unmatched':1,'exact_refs':1,'unresolved_refs':1,'conflict_refs':0}}
    elif op=='attachment_page':
     args=b['args'];assert set(args)=={'conversation_id','after_sha'}
     state.setdefault('attachment_requests',[]).append(args)
     root={'scope':'conversation_attachment_metadata','conversation_id':args['conversation_id'],'execution_authorized':False}
     if state.get('attachment_mode')=='unbound':d={**root,'status':'ATTACHMENT_METADATA_NOT_BOUND','items':[]}
     else:
      more=bool(state.get('attachment_mode')=='paging' and args['after_sha'] is None)
      d={**root,'status':'ATTACHMENT_METADATA_PAGE','items':[{'ref_sha':('b' if args['after_sha'] else 'a')*64,'link_state':'UNRESOLVED','prefix_kind':None,'bytes':None}],'has_more':more,'next_sha':'a'*64 if more else None}

    elif op=='increment_summary':d={'scope':'increment_001_metadata','execution_authorized':False,'status':'INCREMENT_METADATA_SUMMARY','counts':{'captures':1,'stable_messages':2,'visible_versions':2,'truncated_versions':1},'v2_reader_status':'NOT_BOUND'}
    elif op=='increment_page':d={'scope':'increment_001_metadata','conversation_id':b['args']['conversation_id'],'execution_authorized':False,'status':'INCREMENT_METADATA_PAGE','items':[{'message_id':'m','observed_version_sha256':'b'*64,'author_role':'user','source_created_at_ms':100,'representation':'CONNECTOR_VISIBLE_TEXT','connector_truncated':True,'body_utf8_bytes':4}],'has_more':False}
    elif op in ('candidate_review_list','candidate_review_detail'):
     args=b['args'];assert args['project_id']=='P34' and args['kind'] in ('DECISION','TASK');state.setdefault('candidate_requests',[]).append((op,args))
     base={'project_id':args['project_id'],'kind':args['kind'],'authority':'Historical candidate only','execution_authorized':False,'approval_authorized':False,'current_status':'UNKNOWN','disposition':'PENDING'}
     item={**base,'candidate_id':'fixture-candidate','title':'Synthetic historical decision candidate','observed_at':'2026-01-01T00:00:00+00:00','scope':'historical_candidate','review_state':'CANDIDATE','evidence_id':'fixture-evidence','conversation_id':'c','node_id':'project-node','body_sha256':'a'*64,'excerpt_sha256':'b'*64}
     if args['kind']=='TASK':d={**base,'status':'CANDIDATE_REVIEW_NOT_BOUND','items':[]}
     elif state.get('empty_candidate'):d={**base,'status':'NO_HISTORICAL_CANDIDATE','items':[]}
     elif op=='candidate_review_list':d={**base,'status':'HISTORICAL_CANDIDATES','items':[item],'offset':args['offset'],'limit':20,'has_more':bool(state.get('candidate_paging') and args['offset']==0),'projection_as_of':'2026-01-01T00:00:00+00:00'}
     else:
      assert args['candidate_id']=='fixture-candidate'
      d={**base,'status':'HISTORICAL_CANDIDATE_DETAIL','items':[item],'projection_as_of':'2026-01-01T00:00:00+00:00'}
      if state.pop('defer_candidate',False):state['deferred_candidate']=(r,d);return
    elif op in ('project_evidence_search','project_evidence_browse'):
     state['project_requests'].append((op,b['args']))
     if state.get('control_browse') and op=='project_evidence_browse':
      a=b['args'];assert a['project_id']=='P32'
      if state['control_browse']=='error':r.fulfill(status=503,json={'status':'SERVICE_UNAVAILABLE'});return
      row={'scope':'approved_project','project_id':'P32','conversation_id':'fixture','node_id':'fixture-node','title':'Synthetic control source','body_sha256':'a'*64,'author_role':'user','decision_status':'APPROVED_PRIMARY','hash_verified':True,'ref_occurrences':1}
      rows=[] if state['control_browse']=='empty' else [row];d={'project_id':'P32','execution_authorized':False,'mapping_manifest_sha256':'c'*64,'status':'APPROVED_HISTORICAL_MATCHES','approved_conversation_mappings':1,'matching_source_ref_occurrences':len(rows),'page_verified_nodes':len(rows),'offset':a['offset'],'limit':20,'has_more':bool(rows and a['offset']==0),'evidence':rows}
     elif state.get('coverage_mode')=='overlap' and op=='project_evidence_browse':
      a=b['args'];pid=a['project_id'];assert pid in ('P34','P32') and a['offset']==0
      def source(c,n,h,kind):
       return {'project_id':pid,'conversation_id':c,'node_id':n,'author_role':'user','body_sha256':h*64,'decision_status':kind,'decision_sha256':'d'*64,'occurrence_sha256':'e'*64,'source_pack_sha256':'f'*64,'source_shard_sha256':'1'*64,'ref_occurrences':1,'title':c,'hash_verified':True,'scope':'approved_project'}
      rows=[source('Common synthetic conversation','same','a','APPROVED_PRIMARY' if pid=='P34' else 'APPROVED_SECONDARY'),source('Common synthetic conversation','left' if pid=='P34' else 'right','b' if pid=='P34' else 'd','APPROVED_PRIMARY'),source('Only first synthetic' if pid=='P34' else 'Only second synthetic','other','c','APPROVED_PRIMARY')]
      if state.get('overlap_fault') and pid=='P32':rows[0]['body_sha256']='b'*64
      d={'project_id':pid,'authority':'Synthetic historical mapping only','execution_authorized':False,'mapping_manifest_sha256':'c'*64,'status':'APPROVED_HISTORICAL_MATCHES','evidence':rows,'approved_conversation_mappings':2,'stored_digest_match_candidates':3,'matching_source_ref_occurrences':3,'page_verified_nodes':3,'page_unverified_omitted':0,'offset':0,'limit':20,'has_more':False}
      if a.get('order')=='conversation_updated_desc':
       d['order']=a['order']
       for i,row in enumerate(rows):row['conversation_updated_at']='2026-01-03T14:00:00.123456Z' if i<2 else None
       if state.get('timeline_fault'):rows[0]['conversation_updated_at']='2026-02-30T00:00:00.000000Z'
      elif state.get('index_fault') and pid=='P34':rows[0]['body_text']='PRIVATE SENTINEL'
     elif b['args'].get('q')=='revenue-fixture' or state.get('topic_return_fixture') and op=='project_evidence_browse':
      assert b['args']['project_id']=='P34'
      off=b['args']['offset'];row={'scope':'approved_project','project_id':'P34','conversation_id':'c','node_id':'project-node','title':'Synthetic revenue evidence','body_sha256':'a'*64,'author_role':'user','decision_status':'APPROVED_PRIMARY','hash_verified':True,'ref_occurrences':1}
      d={'project_id':'P34','execution_authorized':False,'mapping_manifest_sha256':'b'*64,'status':'APPROVED_HISTORICAL_MATCHES','approved_conversation_mappings':1,'matching_source_ref_occurrences':1,'page_verified_nodes':1,'offset':off,'limit':20,'has_more':off==0,'evidence':[row],'authority':'Historical approved mapping only'}
     elif op=='project_evidence_browse':
      assert b['args']['project_id']=='P34'
      off=b['args']['offset'];base={'scope':'approved_project','project_id':'P34','conversation_id':'c','node_id':'project-node','title':'Approved project source','body_sha256':'a'*64,'author_role':'user','decision_status':'APPROVED_PRIMARY','hash_verified':True,'ref_occurrences':2}
      second={**base,'conversation_id':'d','node_id':'secondary','title':'Second conversation','decision_status':'APPROVED_SECONDARY'}
      items=[base,second,dict(base),{**base,'project_id':'P32','title':'Foreign prohibited'},{**base,'node_id':'bad','hash_verified':False,'title':'Bad hash prohibited'}] if off==0 else [{**base,'conversation_id':'e','node_id':'page2','title':'Next page conversation'}]
      d={'status':'APPROVED_HISTORICAL_MATCHES','approved_conversation_mappings':3,'matching_source_ref_occurrences':4,'page_verified_nodes':2 if off==0 else 1,'offset':off,'limit':20,'has_more':off==0,'evidence':items,'authority':'Historical approved mapping only'}
     elif b['args'].get('q')=='wrong-project':assert b['args']['project_id']=='P34';d={'status':'NO_APPROVED_MATCH','approved_conversation_mappings':1,'matching_source_ref_occurrences':0,'page_verified_nodes':0,'evidence':[]}
     else:assert b['args']['project_id']=='P34';d={'status':'APPROVED_HISTORICAL_MATCHES','approved_conversation_mappings':1,'matching_source_ref_occurrences':2,'page_verified_nodes':1,'evidence':[{'scope':'approved_project','project_id':'P34','conversation_id':'c','node_id':'project-node','title':'Approved project source','body_sha256':'a'*64,'author_role':'user','decision_status':'APPROVED_PRIMARY','hash_verified':True,'ref_occurrences':2}],'authority':'Historical approved mapping only'}
    elif op=='project_evidence':
     state['project_requests'].append((op,b['args']));assert {k:b['args'][k] for k in ('project_id','conversation_id','node_id')} in ({'project_id':'P34','conversation_id':'c','node_id':'project-node'},{'project_id':'P34','conversation_id':'e','node_id':'page2'})
     d={'status':'APPROVED_HISTORICAL_EVIDENCE','project_id':b['args']['project_id'],'execution_authorized':False,'mapping_manifest_sha256':'b'*64,'evidence':[{'scope':'approved_project',**b['args'],'title':'Next page conversation' if b['args']['node_id']=='page2' else 'Approved project source','body_text':'Verified page two evidence' if b['args']['node_id']=='page2' else 'Verified project-only evidence','hash_verified':True,'body_sha256':('d' if state.get('source_mode')=='hash' else 'a')*64,'decision_status':'APPROVED_PRIMARY','author_role':'user'}],'authority':'Historical source only'}
    elif op=='conversations':
     off=b['args']['offset'];state.setdefault('conversation_list_requests',[]).append(off);d={'items':[{'conversation_id':f'c{i}','title':f'Synthetic conversation {i}'} for i in range(50)] if state.get('conversation_paging') and off==0 else [{'conversation_id':'c','title':'Synthetic conversation'}],'limit':50,'offset':off}
    elif op=='evidence':d={'title':'Synthetic evidence','body_text':'<img src=x onerror=alert(1)>','hash_verified':True,'conversation_id':b['args']['conversation_id'],'node_id':b['args']['node_id'],'body_sha256':('d' if state.get('global_source_mode')=='hash' else 'a')*64,'author_role':'user'}
    elif op in ('search','research','science','patents','economics','hybrid'):
     q=b['args']['q'];cursor=b['args'].get('cursor');state.setdefault('literal_requests',[]).append((q,cursor))
     if q=='rare-hindi' and cursor is None:d={'execution_authorized':False,'evidence':[],'status':'NO_MATCH_IN_THIS_WINDOW','scanned_nodes':4096,'has_more':True,'end_of_archive':False,'next_cursor':{'conversation_id':'c','node_id':'n1'}}
     elif q=='rare-hindi' and cursor['node_id']=='n1':d={'execution_authorized':False,'evidence':[],'status':'NO_MATCH_IN_THIS_WINDOW','scanned_nodes':4096,'has_more':True,'end_of_archive':False,'next_cursor':{'conversation_id':'c','node_id':'n2'}}
     elif q=='rare-hindi' and cursor['node_id']=='n2':d={'execution_authorized':False,'evidence':[],'status':'NO_MATCH_IN_THIS_WINDOW','scanned_nodes':4096,'has_more':True,'end_of_archive':False,'next_cursor':{'conversation_id':'c','node_id':'n3'}}
     elif q=='rare-hindi':d={'execution_authorized':False,'evidence':[{'conversation_id':'c','node_id':'rare','title':'Hindi rare match','body_sha256':'a'*64,'author_role':'user','excerpt':'Rare fixture excerpt'}],'scanned_nodes':2,'has_more':False,'end_of_archive':True}
     else:d={'execution_authorized':False,'evidence':[{'conversation_id':'c','node_id':'n','title':'Synthetic evidence','excerpt':'Synthetic text','body_sha256':'a'*64,'author_role':'user'}],'scanned_nodes':2,'has_more':False,'end_of_archive':True,'authority':'Synthetic literal search'}
    elif op=='conversation':
     args=b['args'];assert set(args) in ({'conversation_id'},{'conversation_id','cursor'})
     cid=args['conversation_id'];cursor=args.get('cursor');state.setdefault('conversation_requests',[]).append(args)
     ns=[f'n{i:03d}' for i in range(205)] if state.get('message_paging') or cursor else ['n']
     if cursor:assert cursor['conversation_id']==cid and cursor['node_id'] in ns
     before=ns.index(cursor['node_id'])+1 if cursor else 0;page=ns[before:before+100];more=before+len(page)<len(ns)
     def curs(n):return {'conversation_id':cid,'node_id':n}
     d={'status':'CONVERSATION_WINDOW','conversation_id':cid,'cursor':cursor,'page_limit':100,'execution_authorized':False,'order':'SOURCE_NODE_ID_NOT_CHRONOLOGY','stored_nodes':len(ns),'page_nodes':len(page),'position_start':before+1 if page else None,'position_end':before+len(page) if page else None,'has_more':more,'has_previous':bool(cursor),'next_cursor':curs(page[-1]) if more else None,'previous_cursor':curs(ns[before-101]) if before>100 else None,'evidence':[{'conversation_id':cid,'node_id':n,'title':'Synthetic evidence','excerpt':'Synthetic text','body_sha256':'a'*64,'author_role':'user'} for n in page],'authority':'Synthetic lexical search'}
    else:d={'status':'NOT_VERIFIED','execution_authorized':False}
   else:raise AssertionError(b)
   if a=='read' and op in ('evidence','project_evidence'):
    for row in (d.get('evidence',[]) if op=='project_evidence' else [d]):
     if 'body_text' in row:
      body=row['body_text']+(' अ😀'*12000 if state.get('body_paging') else '')
      start=b['args'].get('body_offset',0);end=min(len(body),start+16000)
      row.update(body_text=body[start:end],body_offset=start,body_end=end,body_total=len(body),body_page_limit=16000,body_unit='UNICODE_CODEPOINT',truncated=len(body)>16000,body_next_offset=end if end<len(body) else None,body_previous_offset=max(0,start-16000) if start else None)
      state.setdefault('body_requests',[]).append((op,b['args']))
   r.fulfill(status=200,json=d);return
  assets={'/':('index.html','text/html'),'/app.js':('app.js','application/javascript'),'/style.css':('style.css','text/css')}
  if path not in assets:state['unexpected'].append(path);r.abort();return
  name,typ=assets[path];r.fulfill(status=200,content_type=typ,body=(ROOT/name).read_bytes())
 context.route('**/*',route);page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)));
 def exact_project_card_button(label,title='P34 · Synthetic Project'):
  card=page.locator('#out .portfolio-cards article').filter(has=page.get_by_role('heading',name=title,exact=True))
  card.wait_for();assert card.count()==1
  button=card.get_by_role('button',name=label,exact=True);assert button.count()==1
  return button
 with page.expect_response(lambda r:r.url==SITE+'/api/portfolio' and r.request.post_data_json.get('action')=='session'):
  page.goto(SITE+'/')
 page.locator('#login').wait_for();assert 'signin-code-send' not in state['auth_actions']
 page.locator('#email').fill('owner@example.test');page.locator('#signin-code-send').click();page.get_by_text('साइन-इन कोड अनुरोध स्वीकार।',exact=True).wait_for()
 page.locator('#signin-code').fill('987654');page.locator('#signin-code-form button').click();page.locator('#metrics article').first.wait_for();assert page.locator('#signin-code').input_value()=='';assert '2 / 4' in page.locator('#migration').inner_text();assert page.locator('#modules button').count()==21
 page.reload();page.locator('#metrics article').first.wait_for();assert state['auth_actions'].count('signin-code-send')==1
 page.locator('#portfolio-filter').wait_for();assert page.locator('.portfolio-cards article').count()==2
 page.get_by_text('मंज़ूर स्रोत कवरेज अभी जुड़ी नहीं; अज्ञात।',exact=True).wait_for()
 assert page.locator('.showcase-visual').count()==2 and page.locator('.showcase-visual img').count()==0 and page.locator('.showcase-visual iframe').count()==0
 assert page.locator('.showcase-node strong').all_text_contents()==['P34','—','—','P32','—','—'] and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 assert 'source_coverage' in state['ops'] # one metadata-only initial coverage check, no body prefetch
 state['coverage_mode']='home';showAt=len(state['ops']);page.get_by_role('button',name='मंज़ूर कवरेज अभी जाँचें',exact=True).click();page.get_by_text('इस सत्र की अलग मंज़ूर स्रोत जाँच उपलब्ध; हर प्रोजेक्ट की संख्या अलग है।',exact=True).wait_for();assert state['ops'][showAt:]==['source_coverage'];assert page.locator('.showcase-node strong').all_text_contents()==['P34','3','1','P32','0','0']
 # Decision desk: synthetic fixture only; exact scoped navigation, no media/model/query prefetch.
 dd_at=len(state['ops']);page.get_by_role('button',name='निर्णय कार्यपत्र',exact=True).first.focus();page.keyboard.press('Enter')
 desk=page.locator('.decision-desk');desk.wait_for();assert 'P34 · Synthetic Project' in desk.inner_text() and 'P32 ·' not in desk.inner_text();assert len(state['ops'])==dd_at and page.evaluate("document.activeElement===document.querySelector('.decision-desk h3')")
 assert desk.locator('img,iframe,a').count()==0 and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.locator('#language').click();page.get_by_role('heading',name='Decision brief · P34 · Synthetic Project').wait_for();assert 'Actual revenue and commercial readiness are unknown' in desk.inner_text() and 'Public use, impact and launch readiness are not established' in desk.inner_text()
 page.locator('#portfolio-coverage-filter').select_option('unmapped');assert not desk.is_visible() and page.locator('.showcase-grid .showcase-card').count()==1
 page.get_by_role('button',name='Review decision brief',exact=True).click();assert 'P32 · Other synthetic' in desk.inner_text() and 'No approved mapping in this check' in desk.inner_text()
 page.locator('#portfolio-coverage-filter').select_option('verified');assert not desk.is_visible() and page.locator('.showcase-grid .showcase-card').count()==1
 page.get_by_role('button',name='Review decision brief',exact=True).click();dd_at=len(state['ops']);page.get_by_role('button',name='Review revenue for this project',exact=True).click();page.locator('#revenue-project').wait_for();assert page.locator('#revenue-project').input_value()=='P34' and len(state['ops'])==dd_at
 # Explicitly restore the unselected revenue state for pre-existing initial-state assertions.
 page.locator('#revenue-project').select_option('');assert page.locator('#revenue-check-demand').count()==0
 page.locator('[data-op=projects]').click();desk.wait_for();assert page.locator('#portfolio-coverage-filter').input_value()=='verified';page.get_by_role('button',name='Close decision brief',exact=True).click();assert not desk.is_visible() and page.evaluate("document.activeElement.textContent==='Review decision brief'")
 page.get_by_role('button',name='Clear portfolio filters',exact=True).click();assert page.locator('#portfolio-coverage-filter').input_value()=='';page.locator('#language').click();page.locator('#portfolio-filter').wait_for()
 print(f'PASS actual decision brief fixture {width}px: keyboard focus, bilingual, approved/zero-map filtering, scoped revenue without extra request, close/reset, no images or overflow')
 page.locator('#portfolio-filter').fill('Synthetic Project');page.locator('#portfolio-status').select_option('PARTIAL');assert page.locator('.showcase-grid .showcase-card').count()==1
 return_ops=len(state['ops']);exact_project_card_button('संदर्भ खोलें').click();page.get_by_text('Recorded next action',exact=True).wait_for();page.get_by_role('button',name='पोर्टफोलियो पर लौटें',exact=True).click();page.locator('#portfolio-filter').wait_for();assert state['ops'][return_ops:]==['context','projects']
 assert page.locator('#portfolio-filter').input_value()=='Synthetic Project' and page.locator('#portfolio-status').input_value()=='PARTIAL' and page.locator('#project').input_value()=='P34' and page.locator('.showcase-grid .showcase-card').count()==1
 assert page.evaluate("document.activeElement===document.querySelector('.showcase-grid .showcase-primary')")
 page.locator('#language').click();page.get_by_text('From knowledge to evidence, from evidence to decisions',exact=True).wait_for();assert page.locator('#portfolio-filter').input_value()=='Synthetic Project' and page.locator('#portfolio-status').input_value()=='PARTIAL' and page.locator('.showcase-grid .showcase-card').count()==1
 page.get_by_role('button',name='Clear portfolio filters',exact=True).click();assert page.locator('#portfolio-filter').input_value()=='' and page.locator('#portfolio-status').input_value()=='' and page.locator('.showcase-grid .showcase-card').count()==2 and page.evaluate("document.activeElement===document.querySelector('#portfolio-filter')")
 page.locator('#language').click();page.locator('#portfolio-filter').wait_for();assert page.locator('#portfolio-filter').input_value()=='' and page.locator('#portfolio-status').input_value()==''
 page.locator('#language').click();page.get_by_text('From knowledge to evidence, from evidence to decisions',exact=True).wait_for();assert page.get_by_role('group',name='Generic evidence schematic, not an actual project image').count()==2;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.locator('#language').click();page.locator('#portfolio-filter').wait_for()
 state['coverage_mode']=None;page.get_by_role('button',name='मंज़ूर कवरेज अभी जाँचें',exact=True).click();page.get_by_text('मंज़ूर स्रोत कवरेज अभी जुड़ी नहीं; अज्ञात।',exact=True).wait_for();assert page.locator('.showcase-node strong').all_text_contents()==['P34','—','—','P32','—','—']
 page.locator('#portfolio-filter').fill('Commerce');assert page.locator('.portfolio-cards article').count()==1;assert 'Other synthetic' in page.locator('.portfolio-cards').inner_text()
 page.locator('#portfolio-filter').fill('');page.locator('#portfolio-status').select_option('PARTIAL');assert page.locator('.portfolio-cards article').count()==1
 page.locator('#portfolio-status').select_option('');assert page.locator('.portfolio-cards article').count()==2
 page.locator('#q').fill('synthetic')
 for b in page.locator('#modules button').all():
  op=b.get_attribute('data-op');count=len(state['ops']);b.click();page.wait_for_function("document.getElementById('status').textContent === ''");
  if op=='revenue_intelligence':assert len(state['ops'])==count;continue
  if op in ('research','science','patents','economics','hybrid','decisions'):assert state['ops'][count:]==['projects','source_coverage'];continue
  assert ('project_evidence_browse' if op=='graph' else 'summary' if op in ('audit','recovery') else 'attachment_summary' if op=='documents' else op) in state['ops'][count:],op
 state['control_bound']=True;page.locator('[data-op=project_control_center]').click();page.locator('#control-query').wait_for();assert page.get_by_text('Synthetic project',exact=True).count()==1;assert page.locator('.control-link a').get_attribute('rel')=='noopener noreferrer';assert page.locator('.control-link a').get_attribute('href')=='https://fixture-app.fixture-tenant.chatgpt.site/'
 page.locator('#control-query').fill('missing');assert page.locator('.portfolio-cards article').count()==0;page.locator('#control-query').fill('Synthetic project');assert page.locator('.portfolio-cards article').count()==1;assert page.get_by_text('Synthetic task',exact=True).count()==1;page.locator('#control-query').fill('Synthetic task');assert page.locator('.portfolio-cards article').count()==1
 page.locator('#control-task').select_option('DONE');assert page.locator('.portfolio-cards article').count()==0;page.locator('#control-task').select_option('TODO');assert page.locator('.portfolio-cards article').count()==1
 page.locator('#language').click();page.get_by_text('Reviewed work snapshot',exact=True).wait_for();assert page.locator('#control-query').input_value()=='Synthetic task';page.locator('#language').click();page.locator('#control-query').wait_for();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 state['control_browse']='paged';page.get_by_role('button',name='मंज़ूर स्रोत',exact=True).click();page.get_by_role('button',name='उसी कार्य केंद्र पर लौटें',exact=True).wait_for();page.get_by_role('button',name='अगला',exact=True).click();page.get_by_role('button',name='उसी कार्य केंद्र पर लौटें',exact=True).wait_for();assert state['project_requests'][-1][1]['offset']==20
 page.get_by_role('button',name='पिछला',exact=True).click();page.get_by_role('button',name='उसी कार्य केंद्र पर लौटें',exact=True).wait_for();assert state['project_requests'][-1][1]['offset']==0;page.get_by_role('button',name='उसी कार्य केंद्र पर लौटें',exact=True).click();page.locator('#control-query').wait_for();assert page.locator('#control-query').input_value()=='Synthetic task';assert page.evaluate("document.activeElement.textContent==='Synthetic project'")
 for mode in ['empty','error']:
  state['control_browse']=mode;page.get_by_role('button',name='मंज़ूर स्रोत',exact=True).click();page.get_by_role('button',name='उसी कार्य केंद्र पर लौटें',exact=True).wait_for();page.get_by_role('button',name='उसी कार्य केंद्र पर लौटें',exact=True).click();page.locator('#control-query').wait_for();assert page.locator('#control-query').input_value()=='Synthetic task'
 state['control_browse']=None
 state['control_bound']=False;page.locator('[data-op=project_control_center]').click();page.get_by_text('मालिक का सत्यापित कार्य केंद्र अभी उपलब्ध नहीं है।',exact=True).wait_for();assert page.locator('.control-link').count()==0
 state['control_unavailable']=True;page.get_by_role('button',name='समीक्षित स्नैपशॉट फिर जाँचें',exact=True).click();page.get_by_text('स्नैपशॉट हैश मेल नहीं खाता',exact=True).wait_for();assert page.locator('.control-link').count()==0 and page.locator('#control-query').count()==0
 state['control_unavailable']=False;state['control_pending']=True;page.get_by_role('button',name='समीक्षित स्नैपशॉट फिर जाँचें',exact=True).click();page.get_by_text('इस सत्र की एकमात्र स्नैपशॉट पुष्टि जारी है; कोई डेटा अभी प्रमाणित नहीं।',exact=True).wait_for();assert page.locator('.control-link').count()==0 and page.locator('#control-query').count()==0
 state['control_pending']=False;page.locator('[data-op=projects]').click();page.locator('#portfolio-filter').wait_for();assert page.locator('.showcase-grid .showcase-card').count()==2
 state['coverage_mode']='home';before=len(state['ops']);page.locator('[data-op=research]').click();page.locator('#topic-match').wait_for();assert state['ops'][before:]==['projects','source_coverage'];assert 'Synthetic Project' in page.locator('#out').inner_text() and 'Other synthetic' in page.locator('#out').inner_text()
 page.locator('#topic-match').select_option('unlinked');assert 'Other synthetic' in page.locator('#out').inner_text() and 'Synthetic Project' not in page.locator('#out').inner_text();page.locator('#topic-match').select_option('covered');assert 'Synthetic Project' in page.locator('#out').inner_text() and 'Other synthetic' not in page.locator('#out').inner_text()
 page.locator('#topic-match').select_option('all');page.locator('#topic-project-filter').fill('Synthetic Project');page.locator('#topic-cluster').select_option('Knowledge');exact_project_card_button('प्रोजेक्ट संदर्भ').click();page.get_by_role('button',name='विषय के प्रोजेक्ट प्रमाण पर लौटें',exact=True).click();page.locator('#topic-project-filter').wait_for();assert page.locator('#topic-project-filter').input_value()=='Synthetic Project' and page.locator('#topic-cluster').input_value()=='Knowledge';assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.locator('#language').click();page.get_by_text('Recorded projects and their evidence',exact=True).wait_for();page.locator('#language').click();page.get_by_text('दर्ज प्रोजेक्ट और उनके प्रमाण',exact=True).wait_for()
 before=len(state['ops']);page.locator('[data-op=revenue_intelligence]').click();page.locator('#revenue-project').wait_for();assert len(state['ops'])==before;assert page.locator('#revenue-check-demand').count()==0
 page.locator('#revenue-project').select_option('P34');page.locator('#revenue-query').fill('revenue-fixture');page.locator('#revenue-check-demand').select_option('SELF_CHECKED');page.get_by_role('button',name='मंज़ूर प्रमाण खोजें',exact=True).click();page.get_by_text('Synthetic revenue evidence',exact=True).wait_for();assert state['project_requests'][-1]==('project_evidence_search',{'project_id':'P34','q':'revenue-fixture','offset':0})
 page.get_by_role('button',name='अगला',exact=True).click();page.get_by_text('Synthetic revenue evidence',exact=True).wait_for();assert state['project_requests'][-1][1]['offset']==20
 page.get_by_role('button',name='मूल प्रमाण देखें',exact=True).click();page.get_by_text('Verified project-only evidence',exact=True).wait_for();page.get_by_role('button',name='उसी रेवेन्यू प्रमाण पेज पर लौटें',exact=True).click();page.get_by_text('Synthetic revenue evidence',exact=True).wait_for();page.get_by_role('button',name='रेवेन्यू इंटेलिजेंस पर लौटें',exact=True).click();page.locator('#revenue-project').wait_for();assert page.locator('#revenue-check-demand').input_value()=='SELF_CHECKED' and page.locator('#revenue-query').input_value()=='revenue-fixture'
 # Criterion review link from exact same-project metadata and matching coverage manifest, not approval or payment.
 state['coverage_mode']='ref-link';page.get_by_role('button',name='मंज़ूर कवरेज अभी जाँचें',exact=True).click();page.wait_for_function("Array.from(document.querySelectorAll('button')).some(b=>b.textContent==='मंज़ूर कवरेज अभी जाँचें'&&!b.disabled)");page.wait_for_function("document.querySelector('.revenue-triage-summary').textContent.includes('हैश-जाँचे प्रोजेक्ट संदेश: 1')")
 page.get_by_role('button',name='मंज़ूर प्रमाण खोजें',exact=True).click();page.locator('#revenue-source-criterion').wait_for(); before_ref=len(state['ops']);page.locator('#revenue-source-criterion').select_option('rights');page.get_by_role('button',name='चुनी जाँच का समीक्षा संदर्भ रखें/बदलें',exact=True).click();assert len(state['ops'])==before_ref
 page.get_by_role('button',name='रेवेन्यू इंटेलिजेंस पर लौटें',exact=True).click();page.get_by_text('इस सत्र का समीक्षा संदर्भ · स्रोत हैश: '+'a'*64,exact=True).wait_for();assert page.locator('#revenue-check-rights').input_value()=='UNKNOWN' and 'बाहरी निपटान: अज्ञात' in page.locator('#out').inner_text()
 page.locator('#revenue-project').select_option('P32');assert page.get_by_role('button',name='संदर्भ खोलें',exact=True).count()==0;page.locator('#revenue-project').select_option('P34');assert page.get_by_role('button',name='संदर्भ खोलें',exact=True).count()==1;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 # V2 same-manifest zero-coverage reconciliation must drop hidden criterion in nonselected project.
 page.locator('#revenue-check-filter').select_option('BLOCKED');assert page.get_by_role('button',name='संदर्भ खोलें',exact=True).count()==0;page.locator('#revenue-project').select_option('P32')
 state['coverage_mode']='ref-nohash';page.get_by_role('button',name='मंज़ूर कवरेज अभी जाँचें',exact=True).click();page.wait_for_function("Array.from(document.querySelectorAll('button')).some(b=>b.textContent==='मंज़ूर कवरेज अभी जाँचें'&&!b.disabled)")
 state['coverage_mode']='ref-link';page.get_by_role('button',name='मंज़ूर कवरेज अभी जाँचें',exact=True).click();page.wait_for_function("Array.from(document.querySelectorAll('button')).some(b=>b.textContent==='मंज़ूर कवरेज अभी जाँचें'&&!b.disabled)")
 page.locator('#revenue-project').select_option('P34');page.locator('#revenue-check-filter').select_option('ALL');assert page.get_by_role('button',name='संदर्भ खोलें',exact=True).count()==0
 page.get_by_role('button',name='मंज़ूर प्रमाण खोजें',exact=True).click();page.locator('#revenue-source-criterion').select_option('rights');page.get_by_role('button',name='चुनी जाँच का समीक्षा संदर्भ रखें/बदलें',exact=True).click();page.get_by_role('button',name='रेवेन्यू इंटेलिजेंस पर लौटें',exact=True).click();page.get_by_role('button',name='संदर्भ खोलें',exact=True).wait_for()
 page.get_by_role('button',name='संदर्भ खोलें',exact=True).click();page.get_by_text('Verified project-only evidence',exact=True).wait_for();assert state['project_requests'][-1]==('project_evidence',{'project_id':'P34','conversation_id':'c','node_id':'project-node'})
 state['topic_return_fixture']=True;page.get_by_role('button',name='उसी रेवेन्यू प्रमाण पेज पर लौटें',exact=True).click();page.get_by_text('Synthetic revenue evidence',exact=True).wait_for();page.get_by_role('button',name='रेवेन्यू इंटेलिजेंस पर लौटें',exact=True).click();page.get_by_role('button',name='संदर्भ हटाएँ',exact=True).click();assert page.get_by_role('button',name='संदर्भ खोलें',exact=True).count()==0;state['topic_return_fixture']=False;state['coverage_mode']='home';page.get_by_role('button',name='मंज़ूर कवरेज अभी जाँचें',exact=True).click()
 # New per-project opportunity checks are local and never carry across projects.
 before=len(state['ops']);page.locator('#revenue-project').select_option('P32');assert page.locator('#revenue-check-demand').input_value()=='UNKNOWN';page.locator('#revenue-check-rights').select_option('BLOCKED');assert page.locator('.revenue-triage-summary h4').inner_text()=='P32 · Other synthetic'
 page.locator('#revenue-project').select_option('P34');assert page.locator('#revenue-check-demand').input_value()=='SELF_CHECKED' and page.locator('#revenue-check-rights').input_value()=='UNKNOWN';page.locator('#revenue-check-settlement').select_option('SELF_CHECKED');assert 'बाहरी निपटान: अज्ञात' in page.locator('#out').inner_text()
 page.locator('#revenue-project').select_option('P32');assert page.locator('#revenue-check-rights').input_value()=='BLOCKED';page.locator('#revenue-project').select_option('P34');assert page.locator('#revenue-check-settlement').input_value()=='SELF_CHECKED' and len(state['ops'])==before;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 # Compare two authorized projects without requests; duplicate/foreign and detached controls do not mutate comparison.
 before=len(state['ops']);page.locator('#compare-a').select_option('P34');page.locator('#compare-b').select_option('P34');assert page.locator('#compare-b').input_value()=='' and page.locator('.decision-compare-card').count()==0
 page.locator('#compare-b').select_option('P32');assert len(state['ops'])==before and page.locator('.decision-compare-card').count()==2
 cards=page.locator('.decision-compare-card');assert 'P34 · Synthetic Project' in cards.nth(0).inner_text() and 'P32 · Other synthetic' not in cards.nth(0).inner_text();assert 'P32 · Other synthetic' in cards.nth(1).inner_text() and 'P34 · Synthetic Project' not in cards.nth(1).inner_text()
 assert 'वास्तविक खरीदार' in cards.nth(0).inner_text() and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 # Keyboard traverses native labelled select controls; two columns on desktop, one on mobile.
 page.locator('#compare-a').focus();page.keyboard.press('Tab');assert page.locator('#compare-b').evaluate('(e)=>document.activeElement===e')
 assert page.locator('.decision-compare-pair').evaluate('(e)=>getComputedStyle(e).gridTemplateColumns.split(" ").length')==(2 if width>720 else 1)
 page.locator('#language').click();page.get_by_text('Compare two projects for a decision',exact=True).wait_for();assert page.locator('#compare-a').input_value()=='P34' and page.locator('#compare-b').input_value()=='P32';page.locator('#language').click();page.get_by_text('दो प्रोजेक्ट की निर्णय तुलना',exact=True).wait_for()
 # Exact metadata-only overlap across selected approved projects, real browser at both widths.
 state['coverage_mode']='overlap';page.get_by_role('button',name='मंज़ूर कवरेज अभी जाँचें',exact=True).click();page.locator('#overlap-a-page').wait_for();before=len(state['project_requests']);page.get_by_role('button',name='साझा स्रोत पेज जाँचें',exact=True).click();page.get_by_text('समान हैश-जाँचे संदेश: 1',exact=True).wait_for();assert len(state['project_requests'][before:])==2 and sorted(state['project_requests'][before:],key=lambda x:x[1]['project_id'])==[('project_evidence_browse',{'project_id':'P32','offset':0}),('project_evidence_browse',{'project_id':'P34','offset':0})]
 assert page.locator('.shared-source-conversation').count()==1 and 'Common synthetic conversation' in page.locator('.shared-source-conversation').inner_text() and 'APPROVED_SECONDARY' in page.locator('.shared-source-conversation').inner_text() and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.locator('#overlap-a-page').focus();page.keyboard.press('Tab');assert page.locator('#overlap-b-page').evaluate('(e)=>document.activeElement===e')
 state['overlap_fault']=True;page.get_by_role('button',name='साझा स्रोत पेज जाँचें',exact=True).click();page.get_by_text('साझा स्रोत जाँच असत्यापित या अनुपलब्ध; परिणाम अज्ञात।',exact=True).wait_for();assert page.locator('.shared-source-conversation').count()==0
 state['overlap_fault']=False;page.locator('#language').click();page.get_by_role('button',name='Check shared source pages',exact=True).wait_for();assert page.locator('.shared-source-conversation').count()==0;page.get_by_role('button',name='Check shared source pages',exact=True).click();page.get_by_text('Exact shared hash-verified messages: 1',exact=True).wait_for();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 # Explicit source timeline on the authorized P34 project card; fixture metadata only.
 before=len(state['project_requests']);exact_project_card_button('Approved source timeline').click();page.get_by_text('Date unknown',exact=True).wait_for();assert state['project_requests'][before:]==[('project_evidence_browse',{'project_id':'P34','offset':0,'order':'conversation_updated_desc'})];assert '2026-01-03 UTC' in page.locator('#out').inner_text() and 'not message, decision or actual research date' in page.locator('#out').inner_text() and page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert page.locator('#out button').count()>=4
 page.locator('#language').click();page.get_by_text('तारीख अज्ञात',exact=True).wait_for();assert '2026-01-03 UTC' in page.locator('#out').inner_text();page.locator('#language').click();page.get_by_text('Date unknown',exact=True).wait_for();state['timeline_fault']=True;page.locator('#language').click();page.get_by_text('स्रोत समयरेखा सत्यापित नहीं।',exact=True).wait_for();assert page.get_by_role('button',name='मूल प्रमाण देखें',exact=True).count()==0;state['timeline_fault']=False;page.locator('#language').click();page.get_by_text('Date unknown',exact=True).wait_for();page.get_by_role('button',name='Back to Revenue Intelligence',exact=True).click();page.locator('#compare-a').wait_for();assert page.locator('#compare-a').input_value()=='P34' and page.locator('#compare-b').input_value()=='P32'
 # Explicit project-level conversation index. Only existing approved metadata browse is requested.
 before=len(state['project_requests']);exact_project_card_button('Approved conversation index').click();page.get_by_role('button',name='Group all approved sources',exact=True).wait_for();assert len(state['project_requests'])==before;page.get_by_role('button',name='Group all approved sources',exact=True).click();page.get_by_text('Distinct verified conversations: 2 · Verified messages: 3 · Hash/size omitted: 0',exact=True).wait_for();assert state['project_requests'][before:]==[('project_evidence_browse',{'project_id':'P34','offset':0})];assert page.locator('.conversation-index-group').count()==2 and page.evaluate('document.documentElement.scrollWidth <= innerWidth');summary=page.locator('.conversation-index-group summary').first;summary.focus();page.keyboard.press('Enter');assert page.locator('.conversation-index-group').first.get_attribute('open') is not None
 page.locator('#conversation-index-title').fill('Only first');assert page.locator('.conversation-index-group').count()==1;page.locator('#conversation-index-title').fill('');assert page.locator('.conversation-index-group').count()==2;assert len(state['project_requests'])==before+1
 state['index_fault']=True;page.get_by_role('button',name='Group all approved sources',exact=True).click();page.get_by_text('Grouped index check unverified or incomplete; no partial cards displayed.',exact=True).wait_for();assert page.locator('.conversation-index-group').count()==0 and 'PRIVATE SENTINEL' not in page.locator('#out').inner_text();state['index_fault']=False;page.get_by_role('button',name='Group all approved sources',exact=True).click();page.get_by_text('Distinct verified conversations: 2 · Verified messages: 3 · Hash/size omitted: 0',exact=True).wait_for();before=len(state['project_requests']);page.locator('#language').click();page.get_by_role('button',name='सभी मंज़ूर स्रोत समूह बनाएं',exact=True).wait_for();assert page.locator('.conversation-index-group').count()==0 and len(state['project_requests'])==before;page.locator('#language').click();page.get_by_role('button',name='Group all approved sources',exact=True).wait_for();assert len(state['project_requests'])==before;page.get_by_role('button',name='Back to Revenue Intelligence',exact=True).click();page.locator('#compare-a').wait_for();assert page.locator('#compare-a').input_value()=='P34' and page.locator('#compare-b').input_value()=='P32'
 page.locator('#language').click();page.get_by_role('button',name='साझा स्रोत पेज जाँचें',exact=True).wait_for();state['coverage_mode']='home';page.get_by_role('button',name='मंज़ूर कवरेज अभी जाँचें',exact=True).click();page.get_by_text('दोनों प्रोजेक्ट की मंज़ूर हैश-जाँची कवरेज चाहिए; तुलना नहीं हुई।',exact=True).wait_for();assert page.locator('.shared-source-conversation').count()==0
 state['topic_return_fixture']=True;page.get_by_role('button',name='पहला · मंज़ूर स्रोत खोलें',exact=True).click();page.get_by_text('Synthetic revenue evidence',exact=True).wait_for();assert state['project_requests'][-1]==('project_evidence_browse',{'project_id':'P34','offset':0});page.get_by_role('button',name='रेवेन्यू इंटेलिजेंस पर लौटें',exact=True).click();page.locator('#compare-a').wait_for();assert page.locator('#compare-a').input_value()=='P34' and page.locator('#compare-b').input_value()=='P32';page.get_by_role('button',name='तुलना साफ करें',exact=True).click();assert page.locator('.decision-compare-card').count()==0
 state['topic_return_fixture']=True;page.locator('#topic-match').select_option('all');page.locator('#topic-project-filter').fill('Synthetic Project');page.locator('#topic-cluster').select_option('Knowledge')
 assert page.locator('#out h3').filter(has_text='P34 · Synthetic Project').count()==1 and page.locator('#out h3').filter(has_text='P32 · Other synthetic').count()==0
 exact_project_card_button('मंज़ूर स्रोत देखें').click();page.get_by_text('Synthetic revenue evidence',exact=True).wait_for();page.get_by_role('button',name='अगला',exact=True).click();page.get_by_text('Synthetic revenue evidence',exact=True).wait_for();page.get_by_role('button',name='मूल प्रमाण देखें',exact=True).click();page.get_by_text('Verified project-only evidence',exact=True).wait_for();page.get_by_role('button',name='उसी रेवेन्यू प्रमाण पेज पर लौटें',exact=True).click();page.get_by_text('Synthetic revenue evidence',exact=True).wait_for();assert state['project_requests'][-1][1]['offset']==20
 before=len(state['ops']);page.get_by_role('button',name='रेवेन्यू इंटेलिजेंस पर लौटें',exact=True).click();page.locator('#topic-project-filter').wait_for();assert len(state['ops'])==before and page.locator('#topic-project-filter').input_value()=='Synthetic Project' and page.locator('#topic-cluster').input_value()=='Knowledge' and page.locator('#topic-match').input_value()=='all';assert page.locator('#revenue-check-settlement').input_value()=='SELF_CHECKED'
 assert page.locator('#out h3').filter(has_text='P34 · Synthetic Project').count()==1;page.locator('#language').click();page.locator('#topic-project-filter').wait_for();assert page.locator('#topic-project-filter').input_value()=='Synthetic Project';page.locator('#language').click();page.locator('#topic-project-filter').wait_for();state['topic_return_fixture']=False
 page.locator('#revenue-engine-filter').select_option('scaling');page.get_by_text('नियंत्रित स्केलिंग',exact=True).wait_for();assert page.get_by_text('बिज़नेस फैक्ट्री',exact=True).count()==0
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.locator('#language').click();page.get_by_text('Controlled scaling',exact=True).wait_for();page.locator('#language').click();page.get_by_text('नियंत्रित स्केलिंग',exact=True).wait_for();state['coverage_mode']=None
 page.locator('[data-op=overlay_workstreams]').click();page.get_by_text('अलग इंडेक्स नहीं जुड़ा',exact=True).wait_for();assert not page.locator('#out button').count()
 state['overlay_mode']='bound';page.locator('[data-op=overlay_workstreams]').click();page.get_by_text('W-2 · Synthetic workstream 2',exact=True).wait_for()
 page.locator('#overlay-filter').fill('W-20');assert page.locator('.portfolio-cards article').count()==1
 page.get_by_role('button',name='अगला पेज',exact=True).click();page.get_by_text('W-22 · Synthetic workstream 22',exact=True).wait_for()
 assert page.locator('#out button').count()==1
 page.get_by_role('button',name='पहला पेज',exact=True).click();page.get_by_text('W-2 · Synthetic workstream 2',exact=True).wait_for()
 state['overlay_mode']='foreign';page.locator('[data-op=overlay_workstreams]').click();page.get_by_text('इंडेक्स उत्तर सत्यापित नहीं।',exact=True).wait_for();assert 'FOREIGN SENTINEL' not in page.locator('#out').inner_text()
 state['overlay_mode']=None
 page.locator('[data-op=projects]').click();page.get_by_role('button',name='मंज़ूर स्रोत कवरेज',exact=True).click();page.get_by_text('मंज़ूर मैपिंग नहीं जुड़ी',exact=True).wait_for()
 state['coverage_mode']='bound';page.locator('[data-op=projects]').click();page.get_by_role('button',name='मंज़ूर स्रोत कवरेज',exact=True).click();page.get_by_text('कैनोनिकल प्रोजेक्ट कवरेज',exact=True).wait_for();assert 'डेटा गायब' in page.locator('#out').inner_text()
 state['coverage_mode']='home';page.locator('[data-op=projects]').click();page.get_by_role('button',name='मंज़ूर स्रोत कवरेज',exact=True).click();page.get_by_text('प्रमाण समीक्षा कतार',exact=True).wait_for();review_ops=len(state['ops']);review_cards=page.locator('#out .portfolio-cards article');assert review_cards.count()==2
 page.locator('#coverage-review-mode').select_option('NODE_CHECK_GAP');assert review_cards.count()==1 and 'कुछ दर्ज नोड जाँच में पास नहीं' in review_cards.inner_text();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.locator('#coverage-review-mode').select_option('NO_APPROVED_MAPPING');assert review_cards.count()==1 and review_cards.get_by_role('button',name='मंज़ूर स्रोत देखें',exact=True).count()==0
 page.locator('#coverage-mode').select_option('verified');assert review_cards.count()==0 and 'इस फिल्टर में कोई प्रोजेक्ट नहीं।' in page.locator('#out').inner_text();assert len(state['ops'])==review_ops
 page.locator('#language').click();page.get_by_text('Evidence review queue',exact=True).wait_for();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.locator('#language').click();page.get_by_text('प्रमाण समीक्षा कतार',exact=True).wait_for()
 state['coverage_mode']='foreign';page.locator('[data-op=projects]').click();page.get_by_role('button',name='मंज़ूर स्रोत कवरेज',exact=True).click();page.get_by_text('स्रोत कवरेज उत्तर सत्यापित नहीं।',exact=True).wait_for();assert 'P99' not in page.locator('#out').inner_text();state['coverage_mode']=None
 page.locator('[data-op=decisions]').click();page.get_by_role('button',name='ऐतिहासिक स्रोत संबंध समीक्षा',exact=True).click();page.get_by_text('स्रोत संबंध नहीं जुड़े',exact=True).wait_for()
 state['association_mode']='bound';page.locator('[data-op=decisions]').click();page.get_by_role('button',name='ऐतिहासिक स्रोत संबंध समीक्षा',exact=True).click();page.get_by_text('W-FIXTURE · अलग इंडेक्स कार्यक्षेत्र लक्ष्य',exact=True).wait_for();assert page.locator('#out button').count()==0
 state['association_mode']='foreign';page.locator('[data-op=decisions]').click();page.get_by_role('button',name='ऐतिहासिक स्रोत संबंध समीक्षा',exact=True).click();page.get_by_text('स्रोत संबंध उत्तर सत्यापित नहीं।',exact=True).wait_for();assert 'W-FOREIGN' not in page.locator('#out').inner_text();state['association_mode']=None
 page.locator('[data-op=decisions]').click();exact_project_card_button('ऐतिहासिक निर्णय समीक्षा').click();page.get_by_text('Recorded next action',exact=True).wait_for();assert page.locator('#panel-state').inner_text()=='ऐतिहासिक रिकॉर्ड'
 state['candidate_paging']=True;page.get_by_role('button',name='ऐतिहासिक समीक्षा कतार',exact=True).click();page.get_by_text('Synthetic historical decision candidate',exact=True).wait_for();page.get_by_role('button',name='अगला',exact=True).click();page.get_by_text('Synthetic historical decision candidate',exact=True).wait_for();assert state['candidate_requests'][-1][1]['offset']==20
 assert 'वर्तमान स्थिति अज्ञात' in page.locator('#out').inner_text()
 page.get_by_role('button',name='उम्मीदवार विवरण').click();page.get_by_text('उम्मीदवार आईडी:',exact=True).wait_for()
 assert '2026-01-01' in page.locator('#out').inner_text() and 'a'*64 in page.locator('#out').inner_text()
 assert page.locator('#out button').count()==2
 page.get_by_role('button',name='मंज़ूर मूल स्रोत देखें').click();page.get_by_text('Verified project-only evidence',exact=True).wait_for()
 state['attachment_mode']='paging';page.get_by_role('button',name='बातचीत अटैचमेंट मेटाडेटा',exact=True).click();page.get_by_role('button',name='अगला',exact=True).click();page.get_by_text('फाइल की पुष्टि नहीं। कोई डाउनलोड नहीं।',exact=True).wait_for();assert state['attachment_requests'][-1]=={'conversation_id':'c','after_sha':'a'*64};assert 'b'*64 in page.locator('#out').inner_text()
 page.locator('#language').click();page.get_by_role('button',name='Back to same approved source',exact=True).wait_for();assert state['attachment_requests'][-1]['after_sha']=='a'*64
 page.locator('#language').click();page.get_by_role('button',name='उसी मंज़ूर मूल स्रोत पर लौटें',exact=True).click();page.get_by_text('Verified project-only evidence',exact=True).wait_for()
 page.get_by_role('button',name='उसी समीक्षा उम्मीदवार पर लौटें',exact=True).click();page.get_by_text('उम्मीदवार आईडी:',exact=True).wait_for();assert state['candidate_requests'][-1][1]['candidate_id']=='fixture-candidate'
 page.get_by_role('button',name='समीक्षा कतार पर लौटें',exact=True).click();page.get_by_text('Synthetic historical decision candidate',exact=True).wait_for();assert state['candidate_requests'][-1][1]['offset']==20
 state['candidate_paging']=False;state['attachment_mode']=None;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.get_by_role('button',name='उम्मीदवार विवरण',exact=True).click();state['source_mode']='hash';page.get_by_role('button',name='मंज़ूर मूल स्रोत देखें').click();page.get_by_text('मूल स्रोत का उत्तर सत्यापित नहीं।',exact=True).wait_for();assert page.locator('#out').get_by_text('Verified project-only evidence').count()==0
 state['source_mode']=None;page.get_by_role('button',name='उसी समीक्षा उम्मीदवार पर लौटें',exact=True).click();page.get_by_text('उम्मीदवार आईडी:',exact=True).wait_for()
 page.locator('[data-op=decisions]').click();exact_project_card_button('ऐतिहासिक निर्णय समीक्षा').click();page.get_by_role('button',name='ऐतिहासिक समीक्षा कतार',exact=True).click();page.get_by_role('button',name='उम्मीदवार विवरण').wait_for()
 state['defer_candidate']=True;page.get_by_role('button',name='उम्मीदवार विवरण').click()
 for _ in range(100):
  if 'deferred_candidate' in state:break
  page.wait_for_timeout(20)
 assert 'deferred_candidate' in state
 page.locator('[data-op=projects]').click();page.locator('#portfolio-filter').wait_for()
 pending,resp=state.pop('deferred_candidate');pending.fulfill(status=200,json=resp);page.wait_for_timeout(150);assert page.locator('#portfolio-filter').count()==1;assert 'Synthetic historical decision candidate' not in page.locator('#out').inner_text()
 page.locator('[data-op=tasks]').click();page.get_by_role('button',name='ऐतिहासिक समीक्षा कतार',exact=True).click();page.get_by_text('निजी उम्मीदवार प्रोजेक्शन अभी अलग से मंज़ूर/कनेक्ट नहीं है।',exact=True).wait_for()
 assert page.locator('#out button').count()==0
 state['empty_candidate']=True;page.locator('[data-op=decisions]').click();exact_project_card_button('ऐतिहासिक निर्णय समीक्षा').click();page.get_by_role('button',name='ऐतिहासिक समीक्षा कतार',exact=True).click();page.get_by_text('इस प्रोजेक्ट और प्रकार में कोई ऐतिहासिक उम्मीदवार नहीं मिला।',exact=True).wait_for();state['empty_candidate']=False
 page.locator('[data-op=graph]').click();page.locator('.graph-branch button').first.wait_for();assert state['project_requests'][-1]==('project_evidence_browse',{'project_id':'P34','offset':0})
 assert page.locator('.graph-branch button').count()==2
 assert 'Foreign prohibited' not in page.locator('#out').inner_text() and 'Bad hash prohibited' not in page.locator('#out').inner_text()
 calls=len(state['project_requests']);page.locator('#graph-filter').fill('Second');assert page.locator('.graph-branch button').count()==1
 page.locator('#graph-filter').fill('');page.locator('#graph-mapping-filter').select_option('APPROVED_SECONDARY');assert page.locator('.graph-branch button').count()==1
 page.get_by_role('button',name='सब समेटें').click();assert page.locator('.graph-branch[open]').count()==0
 page.get_by_role('button',name='सब खोलें').click();assert page.locator('.graph-branch[open]').count()==1
 page.locator('.graph-branch summary').press('Enter');assert page.locator('.graph-branch[open]').count()==0
 page.locator('#graph-mapping-filter').select_option('');assert len(state['project_requests'])==calls
 page.locator('.graph-branch button').first.click();assert page.locator('.graph-branch button[aria-pressed=true]').count()==1;assert len(state['project_requests'])==calls
 page.locator('.graph-inspector').get_by_role('button',name='मूल प्रमाण देखें').click();page.get_by_text('Verified project-only evidence',exact=True).wait_for();assert state['project_requests'][-1][0]=='project_evidence'
 page.get_by_role('button',name='उसी ग्राफ पेज पर लौटें').click();page.get_by_role('button',name='अगला',exact=True).click();page.get_by_text('Next page conversation · 1 स्रोत',exact=True).wait_for()
 assert state['project_requests'][-1]==('project_evidence_browse',{'project_id':'P34','offset':20})
 page.locator('.graph-branch button').click();page.locator('.graph-inspector').get_by_role('button',name='मूल प्रमाण देखें').click();page.get_by_text('Verified page two evidence',exact=True).wait_for()
 assert state['project_requests'][-1][1]['node_id']=='page2';state['attachment_mode']='unbound';page.get_by_role('button',name='बातचीत अटैचमेंट मेटाडेटा',exact=True).click();page.get_by_text('यह ऐतिहासिक स्रोत अभी अलग से अधिकृत और कनेक्ट नहीं है।',exact=True).wait_for();page.get_by_role('button',name='उसी मंज़ूर मूल स्रोत पर लौटें',exact=True).click();page.get_by_text('Verified page two evidence',exact=True).wait_for();state['attachment_mode']=None;page.get_by_role('button',name='उसी ग्राफ पेज पर लौटें').click();page.get_by_text('Next page conversation · 1 स्रोत',exact=True).wait_for()
 assert state['project_requests'][-1][1]['offset']==20
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.locator('#language').click();page.get_by_text('Next page conversation · 1 sources',exact=True).wait_for();page.locator('#language').click();page.get_by_text('Next page conversation · 1 स्रोत',exact=True).wait_for()
 page.locator('[data-op=context]').click();page.get_by_role('button',name='टाइप्ड ज्ञान संबंध',exact=True).click();page.get_by_text('BELONGS_TO →',exact=True).wait_for()
 page.get_by_role('button',name='मंज़ूर मूल स्रोत देखें').click();page.get_by_text('Verified project-only evidence',exact=True).wait_for()
 page.get_by_role('button',name='उसी टाइप्ड पेज पर लौटें').click();page.get_by_text('BELONGS_TO →',exact=True).wait_for()
 page.locator('[data-op=documents]').click();page.locator('#metadata-conversation').fill('c');page.get_by_role('button',name='मेटाडेटा देखें').click();page.get_by_text('फाइल की पुष्टि नहीं। कोई डाउनलोड नहीं।',exact=True).wait_for()
 page.locator('[data-op=conversations]').click();page.get_by_role('button',name='ऐतिहासिक इन्क्रिमेंट मेटाडेटा').click();page.locator('#metadata-conversation').fill('00000000-0000-0000-0000-000000000001');page.get_by_role('button',name='मेटाडेटा देखें').click();page.get_by_text('संदेश सामग्री उपलब्ध नहीं।',exact=True).wait_for()
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.locator('[data-op=agents]').click();page.get_by_text('इस मॉड्यूल का डेटा/सेवा अभी उपलब्ध नहीं। कोई लाइव कार्रवाई संभव नहीं।').wait_for()
 before=len(state['ops']);page.locator('[data-op=audit]').click();page.get_by_text('गिनती स्रोत की स्वतंत्र पूर्णता या बैकअप रिस्टोर का प्रमाण नहीं है।').wait_for();assert state['ops'][before:]==['summary','source_coverage'];page.get_by_text('2. मंज़ूर स्रोतों की हैश-जाँच',exact=True).wait_for()
 before=len(state['ops']);page.locator('[data-op=recovery]').click();page.get_by_text('4. बैकअप और रिस्टोर का प्रमाण',exact=True).wait_for();assert state['ops'][before:]==['summary','capture_status','attachment_summary'];assert 'अनसुलझे संदर्भ: 1' in page.locator('#out').inner_text();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.get_by_role('button',name='अटैचमेंट मेटाडेटा खोलें',exact=True).click();page.locator('#metadata-conversation').wait_for()

 page.locator('#q').fill('rare-hindi');page.locator('#search-form button').click();page.get_by_role('button',name='आगे खोजें').wait_for();assert len([x for x in state['literal_requests'] if x[0]=='rare-hindi'])==3
 assert 'NO_MATCH_IN_THIS_WINDOW' in page.locator('#out').inner_text();page.get_by_role('button',name='आगे खोजें').click();page.get_by_text('Hindi rare match',exact=True).wait_for();assert len([x for x in state['literal_requests'] if x[0]=='rare-hindi'])==4
 assert '12,290' in page.locator('#out').inner_text() or '12290' in page.locator('#out').inner_text()
 search_calls=len([x for x in state['literal_requests'] if x[0]=='rare-hindi'])
 page.get_by_role('button',name='बातचीत खोलें',exact=True).click();page.get_by_role('button',name='मूल प्रमाण देखें',exact=True).click();page.get_by_text('<img src=x onerror=alert(1)>',exact=True).wait_for()
 state['attachment_mode']='paging';page.get_by_role('button',name='बातचीत अटैचमेंट मेटाडेटा',exact=True).click();page.get_by_role('button',name='अगला',exact=True).click();page.get_by_text('फाइल की पुष्टि नहीं। कोई डाउनलोड नहीं।',exact=True).wait_for()
 assert state['attachment_requests'][-1]['after_sha']=='a'*64
 page.locator('#language').click();page.get_by_role('button',name='Back to same evidence',exact=True).wait_for();assert 'Conversations' in page.locator('#metrics').inner_text();assert 'Imported count' in page.locator('#migration').inner_text() or 'Imported message count' in page.locator('#migration').inner_text();assert state['attachment_requests'][-1]['after_sha']=='a'*64
 page.locator('#language').click();page.get_by_role('button',name='उसी मूल प्रमाण पर लौटें',exact=True).click();page.get_by_text('<img src=x onerror=alert(1)>',exact=True).wait_for();page.get_by_role('button',name='उसी बातचीत पर लौटें',exact=True).click();page.get_by_role('button',name='उसी खोज विंडो पर लौटें',exact=True).click();page.get_by_text('Hindi rare match',exact=True).wait_for()
 assert len([x for x in state['literal_requests'] if x[0]=='rare-hindi'])==search_calls+1 and state['literal_requests'][-1][1]['node_id']=='n3'
 assert '12,290' in page.locator('#out').inner_text() or '12290' in page.locator('#out').inner_text()
 state['attachment_mode']=None;state['global_source_mode']='hash';page.get_by_role('button',name='मूल प्रमाण देखें',exact=True).click();page.get_by_text('मूल प्रमाण नहीं मिला या हैश सत्यापित नहीं।',exact=True).wait_for();assert page.locator('#out').get_by_text('<img src=x onerror=alert(1)>',exact=True).count()==0;state['global_source_mode']=None;page.get_by_role('button',name='उसी खोज विंडो पर लौटें',exact=True).click();page.get_by_text('Hindi rare match',exact=True).wait_for()
 state['conversation_paging']=True;page.locator('[data-op=conversations]').click();page.get_by_role('button',name='अगला',exact=True).click();page.get_by_text('Synthetic conversation',exact=True).wait_for();assert state['conversation_list_requests'][-1]==50
 page.get_by_role('button',name='बातचीत खोलें',exact=True).click();page.get_by_role('button',name='बातचीत अटैचमेंट मेटाडेटा',exact=True).click();page.get_by_role('button',name='उसी बातचीत पर लौटें',exact=True).click();page.get_by_role('button',name='उसी बातचीत सूची पर लौटें',exact=True).click();page.get_by_text('Synthetic conversation',exact=True).wait_for();assert state['conversation_list_requests'][-1]==50
 page.get_by_role('button',name='पिछला',exact=True).click();page.get_by_text('Synthetic conversation 0',exact=True).wait_for();assert state['conversation_list_requests'][-1]==0;state['conversation_paging']=False;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')

 page.locator('#project-q').fill('wrong-project');page.locator('#project-evidence-form button').click();page.get_by_text('NO_APPROVED_MATCH',exact=True).wait_for();assert state['project_requests'][-1][0]=='project_evidence_search'
 page.locator('#project-q').fill('synthetic');page.locator('#project-evidence-form button').click();page.get_by_text('Approved project source',exact=True).wait_for();assert page.locator('#out').get_by_text('Verified project-only evidence').count()==0
 page.get_by_role('button',name='मूल प्रमाण देखें').click();page.get_by_text('Verified project-only evidence',exact=True).wait_for();assert state['project_requests'][-1][0]=='project_evidence'
 state['message_paging']=True;page.locator('[data-op=conversations]').click();page.get_by_role('button',name='बातचीत खोलें',exact=True).click();page.get_by_role('button',name='अगला संदेश पेज',exact=True).wait_for();assert '1–100' in page.locator('#out').inner_text() and '205' in page.locator('#out').inner_text()
 page.get_by_role('button',name='अगला संदेश पेज',exact=True).click();page.get_by_role('button',name='पिछला संदेश पेज',exact=True).wait_for();assert state['conversation_requests'][-1]['cursor']['node_id']=='n099' and '101–200' in page.locator('#out').inner_text()
 page.get_by_role('button',name='अगला संदेश पेज',exact=True).click();page.get_by_role('button',name='पहला संदेश पेज',exact=True).wait_for();assert state['conversation_requests'][-1]['cursor']['node_id']=='n199' and '201–205' in page.locator('#out').inner_text();assert page.get_by_role('button',name='मूल प्रमाण देखें',exact=True).count()==5
 page.get_by_role('button',name='पिछला संदेश पेज',exact=True).click();page.get_by_role('button',name='अगला संदेश पेज',exact=True).wait_for();assert state['conversation_requests'][-1]['cursor']['node_id']=='n099'
 page.locator('#language').click();page.get_by_role('button',name='Next message page',exact=True).wait_for();assert 'Stored archive message nodes: 205' in page.locator('#out').inner_text();page.locator('#language').click();page.get_by_role('button',name='अगला संदेश पेज',exact=True).wait_for()
 page.get_by_role('button',name='मूल प्रमाण देखें',exact=True).first.click();page.get_by_text('<img src=x onerror=alert(1)>',exact=True).wait_for();page.get_by_role('button',name='बातचीत अटैचमेंट मेटाडेटा',exact=True).click();page.get_by_role('button',name='उसी मूल प्रमाण पर लौटें',exact=True).click();page.get_by_role('button',name='उसी बातचीत पर लौटें',exact=True).click();page.get_by_role('button',name='अगला संदेश पेज',exact=True).wait_for();assert state['conversation_requests'][-1]['cursor']['node_id']=='n099' and '101–200' in page.locator('#out').inner_text();page.get_by_role('button',name='उसी बातचीत सूची पर लौटें',exact=True).click();page.get_by_role('button',name='बातचीत खोलें',exact=True).wait_for();state['message_paging']=False;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.locator('[data-op=conversations]').click();page.get_by_role('button',name='बातचीत खोलें').click();page.get_by_role('button',name='मूल प्रमाण देखें').click();page.get_by_text('<img src=x onerror=alert(1)>',exact=True).wait_for();assert page.locator('#out img').count()==0
 state['body_paging']=True;page.locator('[data-op=conversations]').click();page.get_by_role('button',name='बातचीत खोलें').click();page.get_by_role('button',name='मूल प्रमाण देखें').click();page.get_by_role('button',name='अगला सामग्री पेज').click();page.get_by_role('button',name='पिछला सामग्री पेज').wait_for();assert state['body_requests'][-1][1]['body_offset']==16000 and '16001–32000' in page.locator('#out').inner_text()
 page.get_by_role('button',name='बातचीत अटैचमेंट मेटाडेटा').click();page.get_by_role('button',name='उसी मूल प्रमाण पर लौटें').click();page.get_by_role('button',name='पिछला सामग्री पेज').wait_for();assert state['body_requests'][-1][1]['expected_body_sha256']=='a'*64 and state['body_requests'][-1][1]['body_offset']==16000
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.locator('#language').click();assert page.locator('[data-op=projects]').inner_text()=='Portfolio';page.wait_for_function("document.getElementById('status').textContent === ''");page.locator('[data-op=projects]').click();page.locator('#portfolio-filter').wait_for();page.locator('#portfolio-filter').fill('Other synthetic');page.locator('#portfolio-status').select_option('REVIEW');assert page.locator('.showcase-grid .showcase-card').count()==1;page.locator('#logout').click();page.locator('#login').wait_for();assert page.locator('#out').inner_text()=='' and page.locator('#metrics').inner_text()==''
 page.locator('#email').fill('owner@example.test');page.locator('#signin-code-send').click();page.get_by_text('Sign-in code request accepted.',exact=True).wait_for();page.locator('#signin-code').fill('987654');page.locator('#signin-code-form button').click();page.locator('#portfolio-filter').wait_for();assert page.locator('#portfolio-filter').input_value()=='' and page.locator('#portfolio-status').input_value()=='' and page.locator('.showcase-grid .showcase-card').count()==2
 assert not state['unexpected'] and not errors,(state['unexpected'],errors);context.close();print(f'PASS actual Chromium {width}px: 21 controls including domain/decision project evidence and Revenue research, explicit linked candidate/source/attachment return and OTP/reload, partial counts, conversation/evidence, escaped markup, project-only source explicit reveal and abstention, bilingual, logout, no overflow/network')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('P34_CHROMIUM_EXECUTABLE') or None,headless=True,args=['--no-sandbox','--disable-background-networking'])
 try:
  for w in [1440,390,320]:run(b,w)
 finally:b.close()
