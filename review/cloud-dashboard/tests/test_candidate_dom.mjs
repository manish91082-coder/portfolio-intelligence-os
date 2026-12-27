/** Deterministic DOM-contract harness, not browser/layout proof. Evaluates exact existing app.js in VM. */
import assert from 'node:assert/strict';import vm from 'node:vm';import {readFileSync} from 'node:fs';import {createHash} from 'node:crypto';
const exact=new URL('../public/app.js',import.meta.url),src=readFileSync(exact,'utf8');
assert.equal(createHash('sha256').update(src).digest('hex'),'fa76925ebf2cdfdc55344900a38d022fda77b681429d32b92ad2e8c894305778');
class Element {
 constructor(tag,id=''){this.tag=tag;this.id=id;this.children=[];this.dataset={};this.attrs={};this.value='';this.hidden=false;this._text='';this.className=''}
 append(...xs){this.children.push(...xs.map(x=>typeof x==='string'?Object.assign(new Element('#text'),{_text:x}):x))}
 prepend(...xs){this.children.unshift(...xs)}
 replaceChildren(...xs){this._text='';this.children=[];this.append(...xs)}
 set textContent(s){this._text=String(s);this.children=[]}
 get textContent(){return this._text+this.children.map(c=>c.textContent).join('')}
 setAttribute(k,v){this.attrs[k]=String(v)}
 focus(){}
 reportValidity(){return true}
 querySelectorAll(selector){return flatten(this).filter(x=>selector==='button'?x.tag==='button':selector==='details'?x.tag==='details':false)}
}
function flatten(x){return [x,...x.children.flatMap(flatten)]}
const ids=new Map(),get=id=>{if(!ids.has(id))ids.set(id,new Element('div',id));return ids.get(id)};
const document={getElementById:get,createElement:t=>new Element(t),createTextNode:t=>Object.assign(new Element('#text'),{_text:String(t)}),documentElement:new Element('html'),querySelectorAll:()=>[],addEventListener:()=>{},hidden:false};
const window={addEventListener:()=>{}},calls=[];let owner=false,mode='bound',pending=null;
const base={project_id:'P32',kind:'DECISION',authority:'Historical candidate only',execution_authorized:false,approval_authorized:false,current_status:'UNKNOWN',disposition:'PENDING'};
const item={...base,candidate_id:'fixture-candidate',title:'Fictional historical candidate',observed_at:'2026-01-01T00:00:00+00:00',scope:'historical_candidate',review_state:'CANDIDATE',evidence_id:'fixture-evidence',conversation_id:'c',node_id:'n',body_sha256:'a'.repeat(64),excerpt_sha256:'b'.repeat(64)};
const reply=(payload,status=200)=>({status,ok:status===200,json:async()=>payload});
async function fetch(url,options){assert.equal(url,'/api/portfolio');const b=JSON.parse(options.body);calls.push(b);if(b.action==='session')return owner?reply({status:'AUTHENTICATED'}):reply({},401);if(!owner)return reply({},401);if(b.action==='logout'){owner=false;return reply({status:'SIGNED_OUT'})}
 const a=b.args||{};switch(b.operation){
 case 'summary':return reply({messages:10,target_messages:10,projects:2,conversations:3,import_batches:1,count_target_reached:true});
 case 'search':{
 const root={execution_authorized:false,end_of_archive:false,has_more:true};
 if(!a.cursor||a.cursor.node_id==='w1')return reply({...root,evidence:[],scanned_nodes:4096,next_cursor:{conversation_id:'c',node_id:a.cursor?'w2':'w1'}});
 const row={conversation_id:'c',node_id:'n',title:'Archive fixture result',body_sha256:'a'.repeat(64),author_role:'user',excerpt:'Bounded excerpt'};if(mode==='foreign-literal'){row.scope='approved_project';row.project_id='P26'}
 return reply({...root,evidence:[row],scanned_nodes:2,...(a.cursor.node_id==='w2'?{next_cursor:{conversation_id:'c',node_id:'w3'}}:{has_more:false,end_of_archive:true,next_cursor:null})});
 }
 case 'conversations':return reply({items:[{conversation_id:'c',title:'Archive fixture conversation'}],offset:a.offset,limit:50});
 case 'conversation':{
 const paging=['conversation-paging','conversation-bad-cursor','defer-conversation'].includes(mode)||!!a.cursor,all=paging?Array.from({length:205},(_,i)=>'n'+String(i).padStart(3,'0')):['n'];
 const before=a.cursor?all.indexOf(a.cursor.node_id)+1:0,ns=all.slice(before,before+100),more=before+ns.length<all.length;
 const cursor=n=>({conversation_id:a.conversation_id,node_id:n});
 const d={status:'CONVERSATION_WINDOW',conversation_id:a.conversation_id,cursor:a.cursor??null,page_limit:100,execution_authorized:false,order:'SOURCE_NODE_ID_NOT_CHRONOLOGY',stored_nodes:all.length,page_nodes:ns.length,position_start:ns.length?before+1:null,position_end:ns.length?before+ns.length:null,has_more:more,has_previous:!!a.cursor,next_cursor:more?cursor(ns.at(-1)):null,previous_cursor:before>100?cursor(all[before-101]):null,evidence:ns.map(n=>({conversation_id:mode==='conversation-foreign'?'foreign':a.conversation_id,node_id:n,body_sha256:'a'.repeat(64),author_role:'user',title:'Archive fixture conversation message '+n,excerpt:'Bounded conversation excerpt'}))};
 if(mode==='conversation-bad-cursor')d.next_cursor.conversation_id='foreign';
 if(mode==='defer-conversation')return new Promise(resolve=>{pending=()=>resolve(reply(d))});
 return reply(d);
 }

 case 'evidence':{
 if(mode==='global-error')return reply({},503);
 if(mode==='global-unverified')return reply({status:'HASH_MISMATCH',hash_verified:false});
 return reply({conversation_id:mode==='global-foreign'?'foreign':a.conversation_id,node_id:a.node_id,body_sha256:(mode==='global-hash'?'d':'a').repeat(64),hash_verified:true,author_role:'user',title:'Archive fixture evidence',body_text:'Fixture hash checked body'});
 }
 case 'decisions':case 'tasks':return reply({items:[{project_id:'P32',name:'Fictional project',status:'Historical',next_action:'Recorded only'}],authority:'Historical registry only'});
 case 'projects':return reply({items:[{project_id:'P32',name:'Fictional project',status:'Historical',cluster:'Fixture'}],authority:'Historical registry only'});
 case 'candidate_review_list':{
  const root={...base,kind:a.kind};
  if(mode==='unbound')return reply({...root,status:'CANDIDATE_REVIEW_NOT_BOUND',items:[]});
  if(mode==='empty')return reply({...root,status:'NO_HISTORICAL_CANDIDATE',items:[]});
  if(mode==='foreign')return reply({...root,status:'HISTORICAL_CANDIDATES',items:[{...item,project_id:'P26',title:'FOREIGN SENTINEL'}]});
  if(mode==='authority')return reply({...root,status:'HISTORICAL_CANDIDATES',execution_authorized:true,items:[item]});
  return reply({...root,status:'HISTORICAL_CANDIDATES',items:[{...item,kind:a.kind}],offset:a.offset,limit:20,has_more:false});
 }
 case 'candidate_review_detail':
  assert.deepEqual(a,{project_id:'P32',kind:'DECISION',candidate_id:'fixture-candidate'});
  if(mode==='defer')return new Promise(resolve=>{pending=()=>resolve(reply({...base,status:'HISTORICAL_CANDIDATE_DETAIL',items:[{...item,title:'STALE SENTINEL'}]}))});
  return reply({...base,status:'HISTORICAL_CANDIDATE_DETAIL',items:[item]});
 case 'typed_graph':return reply({project_id:a.project_id,execution_authorized:false,status:'REVIEWED_TYPED_EDGES',projection_as_of:'2026-01-01',items:[{project_id:a.project_id,to_project_id:mode==='foreign'?'P26':a.project_id,scope:'reviewed_typed_edge',execution_authorized:false,from_id:'p',from_kind:'PROJECT',from_title:'Fixture project',to_id:'c',to_kind:'CONVERSATION',to_title:'Fixture conversation',edge_kind:'BELONGS_TO',evidence_id:'e',conversation_id:'c',node_id:'n',body_sha256:'a'.repeat(64),observed_at:'2026-01-01'}],offset:a.offset,limit:20,has_more:false});
 case 'attachment_summary':return reply({scope:'conversation_attachment_metadata',execution_authorized:false,status:'ATTACHMENT_METADATA_SUMMARY',counts:{blobs:1,locators:1,library_rows:2,library_unmatched:1,exact_refs:1,unresolved_refs:1,conflict_refs:0}});
 case 'attachment_page':{
 const root={scope:'conversation_attachment_metadata',conversation_id:mode==='attach-foreign'?'foreign':a.conversation_id,execution_authorized:false};
 if(mode==='attach-unbound')return reply({...root,status:'ATTACHMENT_METADATA_NOT_BOUND',items:[]});
 if(mode==='attach-error')return reply({},503);
 const data={...root,status:'ATTACHMENT_METADATA_PAGE',items:[{ref_sha:(a.after_sha?'b':'a').repeat(64),link_state:'UNRESOLVED',prefix_kind:null,bytes:null}],has_more:mode==='attach-more'&&!a.after_sha,next_sha:mode==='attach-more'&&!a.after_sha?'a'.repeat(64):null};
 if(mode==='defer-attachment')return new Promise(resolve=>{pending=()=>resolve(reply(data))});
 return reply(data);
 }

 case 'source_coverage':{
 const base={scope:'approved_source_coverage',execution_authorized:false};
 if(mode==='unbound')return reply({...base,status:'SOURCE_COVERAGE_NOT_BOUND',items:[],totals:null});
 const k={stored_digest_project_nodes:2,reference_occurrences:3,source_conversations:2,hash_verified_project_nodes:1,hash_verified_conversations:1};
 const r={project_id:mode==='foreign'?'P99':'P32',approved_mapping_pairs:3,...k};
 const data={...base,status:'SOURCE_COVERAGE_REVIEWED',mapping_manifest_sha256:'a'.repeat(64),candidate_limit:500,items:[r],totals:{archive_conversations:5,canonical_projects:1,approved_mapping_pairs:3,projects_with_hash_verified_sources:1,...k}};
 if(mode==='defer')return new Promise(resolve=>{pending=()=>resolve(reply(data))});
 return reply(data);
 }
 case 'source_associations':{
 const root={scope:'historical_source_association_review',review_state:'SOURCE_ASSOCIATION_REVIEW_ONLY',authority:'NONE',active:false,allows_assignment:false,execution_authorized:false,after_candidate:a.after_candidate??null};
 if(mode==='unbound')return reply({...root,status:'SOURCE_ASSOCIATION_NOT_BOUND',items:[],total_candidates:null,next_candidate:null});
 const items=[false,true].map((flat,i)=>({candidate_id:String(i+1).repeat(64),candidate_record_sha:'3'.repeat(64),target_kind:flat?'DORMANT_INDEX_WORKSTREAM':'ORIGINAL_CANONICAL_REGISTRY',target_id:flat?'W-FIXTURE':'P01',source_mode:flat?'FLAT_VISIBLE':'RAW_PAGE',capture_sha:'4'.repeat(64),manifest_sha:'5'.repeat(64),body_sha:'6'.repeat(64),byte_size:12,evidence_rule:flat?'OVERLAY_FLAT_VISIBLE_DIRECTIVE':'ORIGINAL_RAW_PAGE_DIRECTIVE',source_ordinal:flat?0:null,source_file_sha:flat?'7'.repeat(64):null,page_no:flat?null:1,fragment_ordinal:flat?null:0,start_offset:flat?null:0,end_offset:flat?null:8,page_sha:flat?null:'8'.repeat(64),chunk_sha:flat?null:'9'.repeat(64),direct_naming_scope:'CURRENT_OWNER_NAMED_CAPTURE_REVIEW_ONLY',historical_scope:'EXACT_COMPLETE_USER_ROLE_PATTERN_REVIEW_ONLY',review_state:'CANDIDATE',authority:'NONE',active:false,allows_assignment:false}));
 const data={...root,status:'SOURCE_ASSOCIATION_CANDIDATES',version:1,source_manifest_sha:'a'.repeat(64),rowset_sha:'b'.repeat(64),total_candidates:2,items,next_candidate:null};
 if(mode==='foreign')items[0].target_id='W-FOREIGN';
 if(mode==='raw')items[0].body_text='PRIVATE SENTINEL';
 if(mode==='bad-offset')items[0].end_offset=13;
 if(mode==='defer')return new Promise(resolve=>{pending=()=>resolve(reply(data))});
 return reply(data);
 }
 case 'overlay_workstreams':{
 const root={scope:'additional_indexed_workstreams',cohort:'INDEX_WORKSTREAM_CANDIDATE',active:false,allows_conversation_assignment:false,execution_authorized:false,after_row:a.after_row??null};
 if(mode==='unbound')return reply({...root,status:'WORKSTREAM_OVERLAY_NOT_BOUND',items:[],total_workstreams:null,next_row:null});
 const ns=a.after_row===21?[22]:Array.from({length:20},(_,i)=>i+2);
 const data={...root,status:'WORKSTREAM_OVERLAY_REVIEWED',version:1,source_modified_at:'2026-01-01T00:00:00Z',snapshot_sha:'1'.repeat(64),index_manifest_sha:'2'.repeat(64),rowset_sha:'3'.repeat(64),total_workstreams:21,next_row:a.after_row?null:21,items:ns.map(n=>({workstream_id:'W-'+n,workstream_name:'Fixture workstream '+n,index_backup_status:'FOLDER_READY_BACKUP_PENDING',index_artifact_rows:0,index_restore_status:'NOT_TESTED',index_last_checked:'2026-01-01',source_row:n,source_range:`'Project Index'!A${n}:L${n}`,source_row_sha:'a'.repeat(64),review_state:'INDEX_WORKSTREAM_CANDIDATE',active:false,allows_conversation_assignment:false}))};
 if(mode==='foreign'){data.items[0].workstream_id='P32';data.items[0].workstream_name='FOREIGN SENTINEL'}
 if(mode==='raw-status')data.items[0].index_backup_status='RAW SENTINEL';
 if(mode==='raw-name')data.items[0].workstream_name='A@example.test';
 if(mode==='bad-date')data.items[0].index_last_checked='2026-02-30';
 if(mode==='bad-row')data.items[0].source_row=60;
 if(mode==='defer')return new Promise(resolve=>{pending=()=>resolve(reply(data))});
 return reply(data);
 }
 case 'capture_status':return reply({scope:'increment_capture_status',status:'CAPTURE_STATUS_NOT_BOUND',execution_authorized:false,body_access_authorized:false,items:['V2','V3'].map(generation=>({generation,state:'UNKNOWN_NOT_BOUND',counts:mode==='foreign'?{messages:99}:null,capture_sha:null,rowset_sha:null,admission_state:'UNKNOWN_NOT_BOUND'}))});
 case 'increment_summary':return reply({scope:'increment_001_metadata',execution_authorized:false,status:'INCREMENT_METADATA_SUMMARY',counts:{captures:1,stable_messages:2,visible_versions:2,truncated_versions:1},v2_reader_status:'NOT_BOUND'});
 case 'increment_page':return reply({scope:'increment_001_metadata',conversation_id:a.conversation_id,execution_authorized:false,status:'INCREMENT_METADATA_PAGE',items:[{message_id:'m',observed_version_sha256:'b'.repeat(64),author_role:'user',source_created_at_ms:100,representation:'CONNECTOR_VISIBLE_TEXT',connector_truncated:true,body_utf8_bytes:4}],has_more:false,v2_reader_status:'NOT_BOUND'});
 case 'project_evidence':
  assert.deepEqual(a,{project_id:'P32',conversation_id:'c',node_id:'n'});
  if(mode==='source-unbound')return reply({status:'PROJECT_EVIDENCE_NOT_BOUND',execution_authorized:false,authority:'Historical source only'});
  if(mode==='source-error')return reply({},503);
  return reply({status:'APPROVED_HISTORICAL_EVIDENCE',project_id:'P32',mapping_manifest_sha256:'c'.repeat(64),execution_authorized:false,evidence:[{scope:'approved_project',project_id:mode==='source-foreign'?'P26':'P32',conversation_id:'c',node_id:'n',title:'Source',body_text:'Fictional approved original source',hash_verified:true,author_role:'user',decision_status:'APPROVED_PRIMARY',body_sha256:(mode==='source-hash'?'d':'a').repeat(64)}],authority:'Historical source only'});
 default:throw Error('Unexpected fixture route '+b.operation);
 }}
const ctx=vm.createContext({document,window,fetch,console,JSON,Map,Set,Error,String,Number,Array});
vm.runInContext(src,ctx);await new Promise(resolve=>setImmediate(resolve));
const run=(op,args)=>vm.runInContext('run('+JSON.stringify(op)+','+JSON.stringify(args)+')',ctx);
const text=()=>get('out').textContent,buttons=()=>flatten(get('out')).filter(x=>x.tag==='button');
function click(label){const b=buttons().find(x=>x.textContent===label);assert(b,'missing button: '+label);return b.onclick()}
const settle=()=>new Promise(resolve=>setImmediate(resolve));let tests=0;function ok(s){tests++;console.log('PASS '+s)}
owner=true;vm.runInContext("active=true;lang='en'",ctx);
await run('decisions',{project_id:'P32'});assert(text().includes('Recorded only'));await click('Historical review queue');
assert(text().includes('Fictional historical candidate'));assert(text().includes('Current status unknown'));assert.equal(buttons().length,1);assert.equal(calls.at(-1).operation,'candidate_review_list');ok('registry-to-candidate scoped route and pending/unknown status');
await click('Candidate detail');assert(text().includes('2026-01-01'));assert(text().includes('a'.repeat(64)));assert.deepEqual(buttons().map(x=>x.textContent),['Open approved original source','Back to review queue']);ok('read-only candidate detail, historical date and exact provenance; no approve/execute controls');
await click('Open approved original source');assert(text().includes('Fictional approved original source'));assert.equal(calls.at(-1).operation,'project_evidence');ok('explicit source reveal with exact project/conversation/node');
await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:0});await click('Candidate detail');await click('Back to review queue');assert.equal(calls.at(-1).args.offset,0);ok('return to exact review queue offset');
for(const [m,expected] of [['unbound','not separately commissioned'],['empty','No historical candidate'],['foreign','Review response not verified'],['authority','Review response not verified']]){
 mode=m;await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:0});assert(text().includes(expected),m);assert.equal(buttons().length,0,m);assert(!text().includes('FOREIGN SENTINEL'));ok(m+' condition contains no actionable detail');
}
mode='bound';await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:0});mode='defer';const inflight=click('Candidate detail');await settle();assert(pending);await run('projects',{});assert(text().includes('Fictional project'));pending();await inflight;assert(text().includes('Fictional project'));assert(!text().includes('STALE SENTINEL'));ok('deferred candidate response cannot overwrite later navigation');
mode='bound';await run('typed_graph',{project_id:'P32',offset:0});assert(text().includes('BELONGS_TO'));await click('Open approved original source');assert(text().includes('Fictional approved original source'));await click('Back to same typed page');assert.equal(calls.at(-1).args.offset,0);ok('reviewed same-project typed relation and exact original-source return');
mode='foreign';await run('typed_graph',{project_id:'P32',offset:0});assert(text().includes('Typed relationship response not verified'));assert.equal(buttons().length,0);ok('foreign typed edge withheld');
mode='bound';await run('attachment_summary',{});assert(text().includes('Unresolved references: 1'));flatten(get('out')).find(x=>x.id==='metadata-conversation').value='c';await click('View metadata');await settle();assert(text().includes('Unresolved reference')&&text().includes('File unverified. No download.'));assert.equal(buttons().length,1);ok('attachment metadata only, unresolved cannot download');
await run('increment_summary',{});assert(text().includes('increment 002 reader not bound'));flatten(get('out')).find(x=>x.id==='metadata-conversation').value='00000000-0000-0000-0000-000000000001';await click('View metadata');await settle();assert(text().includes('Truncated capture')&&text().includes('Message content not available'));assert.equal(buttons().length,1);ok('historic v1 metadata only, v2 reader not bound and truncated body absent');
await run('increment_summary',{});await click('Separate capture status');assert(text().includes('V2')&&text().includes('V3')&&text().includes('Unknown does not mean zero'));assert(!text().includes('99'));await click('Back to historical metadata');assert.equal(calls.at(-1).operation,'increment_summary');ok('capture status distinct unknown and return to historical metadata');
mode='foreign';await run('capture_status',{});assert(text().includes('Capture response not verified'));assert(!text().includes('99'));ok('unverified capture counts refused');
mode='bound';await run('overlay_workstreams',{});assert(text().includes('Indexed additional workstreams: 21')&&text().includes('Fixture workstream 2')&&text().includes('Not part of the approved project list'));assert.equal(buttons().length,1);const ov=flatten(get('out')).find(x=>x.id==='overlay-filter');ov.value='W-20';ov.oninput();assert(text().includes('Fixture workstream 20'));await click('Next page');assert(text().includes('Fixture workstream 22'));assert.equal(calls.at(-1).args.after_row,21);await click('First page');assert.equal(calls.at(-1).operation,'overlay_workstreams');ok('separate overlay metadata, source provenance, page filter and cursor; no operation buttons');
mode='unbound';await run('overlay_workstreams',{});assert(text().includes('Counts and backup status are unknown'));assert.equal(buttons().length,0);ok('overlay unbound distinct unknown, not zero');
mode='foreign';await run('overlay_workstreams',{});assert(text().includes('Index response not verified'));assert(!text().includes('FOREIGN SENTINEL'));ok('overlay foreign base project denied');
for(const m of ['raw-status','raw-name','bad-date','bad-row']){mode=m;await run('overlay_workstreams',{});assert(text().includes('Index response not verified'));assert(!text().includes('RAW SENTINEL')&&!text().includes('A@example.test'));ok('strict overlay deny '+m)}
mode='defer';const inflightOverlay=run('overlay_workstreams',{});await settle();assert(pending);await run('projects',{});pending();await inflightOverlay;assert(text().includes('Fictional project')&&!text().includes('Fixture workstream'));ok('stale overlay cannot overwrite later navigation');
mode='bound';await run('decisions',{project_id:'P32'});await click('Historical source association review');assert(text().includes('Recorded association candidates: 2')&&text().includes('Original canonical registry target')&&text().includes('Separate indexed workstream target'));assert(text().includes('Source body hash (not content)')&&!text().includes('PRIVATE SENTINEL'));assert.equal(buttons().length,0);ok('historical source association review distinct from decisions and assignment; hashes only');
mode='unbound';await run('source_associations',{});assert(text().includes('Candidate count is unknown, not zero'));assert.equal(buttons().length,0);ok('source association unbound has unknown count');
for(const m of ['foreign','raw','bad-offset']){mode=m;await run('source_associations',{});assert(text().includes('Source association response not verified'));assert(!text().includes('PRIVATE SENTINEL')&&!text().includes('W-FOREIGN'));ok('source association fail closed '+m)}
mode='defer';const inflightAssociation=run('source_associations',{});await settle();assert(pending);await run('projects',{});pending();await inflightAssociation;assert(text().includes('Fictional project')&&!text().includes('Recorded association candidates'));ok('stale association response cannot overwrite navigation');
mode='bound';await run('projects',{});await click('Approved source coverage');assert(text().includes('Approved mapping pairs: 3')&&text().includes('Hash-verified project-message evidence: 1')&&text().includes('does not mean data is absent or conversations are unassigned'));assert(buttons().some(x=>x.textContent==='Open approved sources'));ok('base coverage independent of membership and missing-data claim');
mode='unbound';await run('source_coverage',{});assert(text().includes('Approved-source coverage is unknown'));assert.equal(buttons().length,0);ok('coverage unknown when mapping not bound');
mode='foreign';await run('source_coverage',{});assert(text().includes('Source coverage response not verified'));assert(!text().includes('P99'));ok('foreign coverage withheld');
mode='defer';const inflightCoverage=run('source_coverage',{});await settle();assert(pending);await run('projects',{});pending();await inflightCoverage;assert(text().includes('Fictional project')&&!text().includes('Canonical project coverage'));ok('stale coverage cannot overwrite navigation');
mode='bound';await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:20});await click('Candidate detail');await click('Open approved original source');assert(!buttons().some(x=>x.textContent==='Back to approved sources'));mode='attach-more';await click('Conversation attachment metadata');await click('Next');assert.equal(calls.at(-1).args.after_sha,'a'.repeat(64));assert(text().includes('b'.repeat(64)));await get('language').onclick();await settle();assert(buttons().some(x=>x.textContent==='उसी मंज़ूर मूल स्रोत पर लौटें'));await get('language').onclick();await settle();assert.equal(calls.at(-1).args.after_sha,'a'.repeat(64));mode='bound';await click('Back to same approved source');assert(text().includes('Fictional approved original source'));await click('Back to same review candidate');assert.equal(calls.at(-1).args.candidate_id,'fixture-candidate');await click('Back to review queue');assert.equal(calls.at(-1).args.offset,20);ok('candidate-source-metadata page cursor and bilingual same-source/candidate/offset return');
for(const m of ['attach-unbound','attach-foreign','attach-error']){mode='bound';await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:20});await click('Candidate detail');await click('Open approved original source');mode=m;await click('Conversation attachment metadata');assert(buttons().some(x=>x.textContent==='Back to same approved source'));assert(!text().includes('FOREIGN SENTINEL'));mode='bound';await click('Back to same approved source');await click('Back to same review candidate');await click('Back to review queue');assert.equal(calls.at(-1).args.offset,20);ok('linked metadata return survives '+m)}
for(const m of ['source-foreign','source-hash','source-unbound','source-error']){mode='bound';await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:20});await click('Candidate detail');mode=m;await click('Open approved original source');assert(!text().includes('Fictional approved original source'));assert(!buttons().some(x=>x.textContent==='Conversation attachment metadata'));mode='bound';await click('Back to same review candidate');await click('Back to review queue');assert.equal(calls.at(-1).args.offset,20);ok('linked source response denied without losing return '+m)}
mode='bound';await run('typed_graph',{project_id:'P32',offset:20});await click('Open approved original source');await click('Conversation attachment metadata');await click('Back to same approved source');await click('Back to same typed page');assert.equal(calls.at(-1).args.offset,20);ok('typed source metadata roundtrip preserves offset');
mode='bound';await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:20});await click('Candidate detail');await click('Open approved original source');mode='defer-attachment';const inflightAttach=click('Conversation attachment metadata');await settle();assert(pending);await run('projects',{});pending();await inflightAttach;assert(text().includes('Fictional project'));assert(!buttons().some(x=>x.textContent==='Back to same approved source'));ok('stale attachment cannot replace navigation or restore return context');
mode='bound';await run('search',{q:'archive-fixture'});assert(text().includes('8,194')&&text().includes('Archive fixture result'));assert.equal(calls.at(-1).args.cursor.node_id,'w2');let searchRequests=calls.filter(x=>x.operation==='search').length;
await get('language').onclick();await settle();assert.equal(calls.filter(x=>x.operation==='search').length,searchRequests+1);assert.equal(calls.at(-1).args.cursor.node_id,'w2');await get('language').onclick();await settle();
await click('Open conversation');assert(text().includes('Bounded conversation excerpt'));await click('Open evidence');assert(text().includes('Fixture hash checked body'));mode='attach-more';await click('Conversation attachment metadata');await click('Next');assert.equal(calls.at(-1).args.after_sha,'a'.repeat(64));mode='bound';
await click('Back to same evidence');assert(text().includes('Fixture hash checked body'));await click('Back to same conversation');assert(text().includes('Bounded conversation excerpt'));searchRequests=calls.filter(x=>x.operation==='search').length;await click('Back to same search window');assert.equal(calls.filter(x=>x.operation==='search').length,searchRequests+1);assert.equal(calls.at(-1).args.cursor.node_id,'w2');assert(text().includes('8,194'));await click('Continue search');assert.equal(calls.at(-1).args.cursor.node_id,'w3');assert(text().includes('8,196'));ok('global auto-hop displayed window and cumulative cursor survives bilingual conversation/evidence/attachment return');
for(const m of ['global-foreign','global-hash','global-unverified','global-error']){mode='bound';await run('search',{q:'archive-fixture',cursor:{conversation_id:'c',node_id:'w2'}},8192);mode=m;await click('Open evidence');assert(!text().includes('Fixture hash checked body'));assert(!buttons().some(x=>x.textContent==='Conversation attachment metadata'));mode='bound';await click('Back to same search window');assert.equal(calls.at(-1).args.cursor.node_id,'w2');ok('global evidence denied and exact window preserved '+m)}
mode='foreign-literal';await run('search',{q:'archive-fixture',cursor:{conversation_id:'c',node_id:'w2'}},8192);assert.equal(buttons().length,0);assert(!text().includes('Bounded excerpt'));assert(get('status').textContent.includes('Search window not verified'));ok('foreign scope fields refused in literal results');
mode='bound';await run('conversations',{offset:50});await click('Open conversation');await click('Conversation attachment metadata');await click('Back to same conversation');await click('Back to same conversation list');assert.equal(calls.at(-1).args.offset,50);await click('Previous');assert.equal(calls.at(-1).args.offset,0);ok('archive list return and previous offset exact');
mode='bound';await run('search',{q:'archive-fixture',cursor:{conversation_id:'c',node_id:'w2'}},8192);mode='conversation-foreign';await click('Open conversation');assert(text().includes('Conversation response not verified'));assert(!text().includes('Bounded conversation excerpt'));mode='bound';await click('Back to same search window');ok('foreign conversation withheld with same-window return');
mode='bound';await click('Open evidence');mode='defer-attachment';const globalInflight=click('Conversation attachment metadata');await settle();assert(pending);await run('projects',{});pending();await globalInflight;assert(text().includes('Fictional project'));assert(!buttons().some(x=>x.textContent==='Back to same evidence'));ok('stale global metadata cleared on new navigation');
mode='conversation-paging';await run('conversations',{offset:50});await click('Open conversation');assert(text().includes('Stored archive message nodes: 205')&&text().includes('1–100')&&text().includes('not chronology'));assert.equal(buttons().filter(b=>b.textContent==='Open evidence').length,100);await click('Next message page');assert.equal(calls.at(-1).args.cursor.node_id,'n099');assert(text().includes('101–200'));await click('Next message page');assert.equal(calls.at(-1).args.cursor.node_id,'n199');assert(text().includes('201–205'));assert.equal(buttons().filter(b=>b.textContent==='Open evidence').length,5);assert(!buttons().some(b=>b.textContent==='Next message page'));await click('Previous message page');assert.equal(calls.at(-1).args.cursor.node_id,'n099');assert(text().includes('101–200'));await get('language').onclick();await settle();assert.equal(calls.at(-1).args.cursor.node_id,'n099');assert(text().includes('आर्काइव में दर्ज संदेश नोड: 205'));await get('language').onclick();await settle();assert(text().includes('101–200'));ok('explicit 205-node conversation page counts, next/previous and bilingual cursor retained');
await click('Open evidence');assert.equal(calls.at(-1).args.node_id,'n100');mode='attach-more';await click('Conversation attachment metadata');await click('Next');assert.equal(calls.at(-1).args.after_sha,'a'.repeat(64));mode='conversation-paging';await click('Back to same evidence');await click('Back to same conversation');assert.equal(calls.at(-1).args.cursor.node_id,'n099');assert(text().includes('101–200'));await click('Back to same conversation list');assert.equal(calls.at(-1).args.offset,50);ok('conversation page evidence metadata roundtrip returns exact message window and list offset');
mode='conversation-bad-cursor';await run('conversation',{conversation_id:'c'});assert(text().includes('Conversation response not verified'));assert(!text().includes('Bounded conversation excerpt'));assert(!buttons().some(b=>b.textContent==='Next message page'));ok('foreign conversation page cursor withheld');
mode='conversation-paging';await run('conversation',{conversation_id:'c'});mode='defer-conversation';const pageInflight=click('Next message page');await settle();assert(pending);await run('projects',{});pending();await pageInflight;assert(text().includes('Fictional project'));assert(!text().includes('101–200'));ok('stale paginated conversation response withheld');
mode='bound';await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:0});mode='defer';const inflight2=click('Candidate detail');await settle();assert(pending);await get('logout').onclick();pending();await inflight2;assert.equal(text(),'');assert.equal(get('workspace').hidden,true);assert(!text().includes('STALE SENTINEL'));ok('logout clears and rejects deferred stale render');
owner=true;mode='bound';vm.runInContext('active=true',ctx);await run('candidate_review_list',{project_id:'P32',kind:'DECISION',offset:20});await click('Candidate detail');await click('Open approved original source');mode='defer-attachment';const inflightLogout=click('Conversation attachment metadata');await settle();assert(pending);await get('logout').onclick();pending();await inflightLogout;assert.equal(text(),'');assert.equal(get('workspace').hidden,true);assert.equal(buttons().length,0);ok('logout discards linked attachment and candidate breadcrumbs');
owner=true;mode='bound';vm.runInContext("active=true;lang='en'",ctx);await run('search',{q:'archive-fixture',cursor:{conversation_id:'c',node_id:'w2'}},8192);await click('Open evidence');mode='defer-attachment';const globalLogout=click('Conversation attachment metadata');await settle();assert(pending);await get('logout').onclick();pending();await globalLogout;assert.equal(text(),'');assert.equal(buttons().length,0);assert.equal(vm.runInContext('lastRead',ctx),null);assert.equal(get('q').value,'');ok('global search cursor and linked context discarded on logout with in-flight metadata');
owner=true;mode='conversation-paging';vm.runInContext("active=true;lang='en'",ctx);await run('conversation',{conversation_id:'c'});mode='defer-conversation';const pageLogout=click('Next message page');await settle();assert(pending);await get('logout').onclick();pending();await pageLogout;assert.equal(text(),'');assert.equal(vm.runInContext('lastRead',ctx),null);ok('logout discards pending message cursor and paginated conversation');
owner=true;mode='bound';vm.runInContext("active=true;lang='en'",ctx);await vm.runInContext('enter()',ctx);assert(get('migration').textContent.includes('Imported message count reached target'));assert(get('metrics').textContent.includes('Conversations'));await get('language').onclick();await settle();assert(get('migration').textContent.includes('आयातित संदेशों की गिनती'));assert(get('metrics').textContent.includes('बातचीत'));await get('logout').onclick();assert.equal(get('migration').textContent,'');assert.equal(get('metrics').textContent,'');ok('aggregate header retranslated from same private in-memory counts and logout clears');
console.log('TOTAL '+tests+' deterministic exact-app DOM contract checks; no actual browser/layout/host evidence');
