/** Synthetic-only disposable native PG17.12 acceptance; no real source IDs or bodies. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {validateProjection} from './validator.mjs';
const file=n=>readFileSync(new URL(n,import.meta.url),'utf8');
const sha=x=>createHash('sha256').update(x,'utf8').digest('hex');
const norm=v=>v===null?'-':v===true?'1':v===false?'0':String(v);
const original=JSON.parse(file('./synthetic-fixture.json'));
const P=structuredClone(original), names=['snapshot','source_thread','source_page','source_version','source_fragment','fragment_occurrence','attachment_observation','original_duplicate_ref'];
const ns='p34_userarchive_review',s=P.rows.snapshot[0], table=n=>ns+'.'+n;
const rehash=(n,r)=>{r.row_sha=sha(P.cols[n].map(k=>norm(r[k])).join('|'));return r};
const add=(n,r)=>{P.rows[n].push(rehash(n,r));return r};
const positiveOriginal=validateProjection(original,null,sha);
assert.equal(Object.keys(positiveOriginal.tables).length,8);
// Expand the generic fixture to exercise partial/invalid states without private material.
// Synthetic only, deterministic label-derived hashes; preserved original independently validated.
const thread=P.rows.source_thread.find(x=>x.visibility_state==='ACCESSIBLE_TERMINAL');
const page=P.rows.source_page.find(x=>x.thread_key===thread.thread_key&&x.page_no===thread.page_count);
const priorVersion=P.rows.source_version.find(x=>x.thread_key===thread.thread_key);
const priorFragment=P.rows.source_fragment.find(x=>x.version_key===priorVersion.version_key);
const priorOccurrence=P.rows.fragment_occurrence.find(x=>x.version_key===priorVersion.version_key);
for(const [state,kind,start,end,bytes] of [['PARTIAL_OR_CONFLICTING_VISIBLE_FRAGMENTS','partial',7,10,3],['INVALID_BODY_LENGTH','invalid',0,0,0]]){
 const v=add('source_version',{...priorVersion,version_key:sha('fixture-version-'+kind),source_message_id_sha:sha('fixture-message-'+kind),content_state:state,fragment_count:1,complete_body_sha:null,complete_body_bytes:null});
 const f=add('source_fragment',{...priorFragment,version_key:v.version_key,fragment_key:sha('fixture-fragment-'+kind),start_offset:start,end_offset:end,provider_omitted:false,representation_sha:sha('fixture-representation-'+kind),representation_bytes:bytes,occurrence_count:1,source_fragment_metadata_sha:sha('fixture-fragment-metadata-'+kind)});
 add('fragment_occurrence',{...priorOccurrence,page_key:page.page_key,occurrence_key:sha('fixture-occurrence-'+kind),ordinal:page.returned_occurrences,version_key:v.version_key,fragment_key:f.fragment_key});
 page.returned_occurrences++;thread.version_count++;thread.fragment_count++;thread.occurrence_count++;thread[kind+'_count']++;
 s.expected_versions++;s.expected_fragments++;s.expected_occurrences++;s['expected_'+kind]++;
}
rehash('source_thread',thread);rehash('source_page',page);
// Independent, nonzero synthetic prior metadata sentinels; no body tables populated.
Object.assign(s,{original_conversations:1,original_messages:2,prior_v2_captures:1,prior_v2_threads:1,prior_v2_messages:2,prior_v2_bodies:0,prior_v3_captures:1,prior_v3_threads:2,prior_v3_messages:3,prior_v3_bodies:0});
const receipt=n=>{const hs=P.rows[n].map(r=>r.row_sha).sort();return {count:hs.length,sha256:sha(hs.length?hs.join('\n')+'\n':'')}};
s.projection_payload_sha=sha(names.filter(n=>n!=='snapshot').sort().map(n=>{const r=receipt(n);return n+'|'+r.count+'|'+r.sha256}).join('\n')+'\n');rehash('snapshot',s);
const expected=Object.fromEntries(names.map(n=>[n,receipt(n)]));
const good=validateProjection(P,{capture_sha:s.capture_sha,source_manifest_sha:s.source_manifest_sha,payload_sha:s.projection_payload_sha,tables:expected},sha);
assert.equal(good.payload_sha256,s.projection_payload_sha);assert.equal(P.rows.source_version.length,6);
for(const mutation of [
 p=>p.rows.source_version.find(x=>x.content_state==='COMPLETE_VISIBLE').complete_body_bytes=null,
 p=>p.rows.source_thread[0].source_workspace='FORGED',
 p=>p.rows.source_page[0].capture_sha=sha('foreign'),
 p=>p.rows.source_fragment[0].row_sha=sha('forged'),
 p=>p.rows.snapshot[0].active=true
]){const q=structuredClone(P);mutation(q);assert.throws(()=>validateProjection(q,null,sha))}
console.log('PASS pure synthetic original, full six content states, metadata digest and forged/foreign negatives');
if(process.argv.includes('--validate-only'))process.exit(0);
// Actual native harness is sole supported DB adapter here; fail closed in other environments.
assert.equal(process.env.P34_NATIVE_DATABASE,'portfolio');
assert.match(process.env.P34_NATIVE_SOCKET??'',/^\/tmp\/p34-native-fixture-[a-zA-Z0-9]+$/);
const adapter=process.env.P34_PGLITE_MODULE;
assert(adapter?.startsWith('file:///review/native-fixture-harness/native-pg-adapter.mjs')&&adapter==='file:///review/native-fixture-harness/native-pg-adapter.mjs');
const {PGlite}=await import(adapter),db=await PGlite.create();
let completed=0;
const check=(condition,label)=>{assert(condition,label);completed++;console.log('PASS native '+label)};
async function denied(sql,params,code,label){await assert.rejects(db.query(sql,params),e=>e.code===code);check(true,label)}
async function insert(n,r){const cols=[...P.cols[n],'row_sha'];await db.query('INSERT INTO '+table(n)+' ('+cols.join(',')+') VALUES ('+cols.map((_,i)=>'$'+(i+1)).join(',')+')',cols.map(k=>r[k]))}
const verifySql=file('./verify-readonly.sql'),rollback=file('./rollback-review-only.sql');
const priorKeys=['original_conversations','original_messages','v2_captures','v2_threads','v2_messages','v2_bodies','v3_captures','v3_threads','v3_messages','v3_bodies'];
const priorValues=[1,2,1,1,2,0,1,2,3,0];
const parityKeys=['bad_threads','bad_pages','bad_versions','bad_fragments','bad_duplicate_refs','bad_schema_acl','bad_table_acl','bad_column_acl','bad_function_acl'];
async function summary(pin=s.capture_sha){const r=await db.query(verifySql,[pin]);assert.equal(r.rows.length,1);return r.rows[0]}
function verifyExact(r){
 assert.deepEqual([Number(r.matching_snapshots),Number(r.all_snapshots)],[1,1]);
 assert.equal(r.actual_payload_sha,s.projection_payload_sha);assert.equal(r.snapshot_payload_sha,s.projection_payload_sha);
 assert.equal(r.table_receipts.length,names.length);
 for(const x of r.table_receipts){assert(expected[x.table]);assert.equal(Number(x.count),expected[x.table].count);assert.equal(x.sha256,expected[x.table].sha256);assert.equal(Number(x.bad_row_hashes),0)}
 assert(parityKeys.every(k=>Number(r[k])===0));
 assert.deepEqual(priorKeys.map(k=>Number(r[k])),priorValues)
}
async function readOnly(){await db.exec('BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY');try{const r=await summary();verifyExact(r);await db.exec('COMMIT');return r}catch(e){await db.exec('ROLLBACK');throw e}}
const existingSchemas=async()=> (await db.query("SELECT nspname FROM pg_namespace WHERE nspname !~ '^pg_' AND nspname<>'information_schema' ORDER BY 1")).rows.map(r=>r.nspname);
try{
 // Distinct fixture owner and ordinary restricted role, neither login nor privileged. No credentials.
 await db.exec("CREATE ROLE p34_fixture_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS; CREATE ROLE p34_dashboard_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS; CREATE ROLE p34_unrelated_fixture NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS; GRANT CREATE ON DATABASE portfolio TO p34_fixture_owner; SET ROLE p34_fixture_owner");
 await db.exec("CREATE SCHEMA p34; CREATE TABLE p34.conversations(id int PRIMARY KEY); INSERT INTO p34.conversations VALUES (1); CREATE TABLE p34.messages(id int PRIMARY KEY); INSERT INTO p34.messages VALUES(1),(2); CREATE SCHEMA p34_capture_v2; CREATE SCHEMA p34_capture_v3");
 for(const [n,counts] of [['p34_capture_v2',[1,1,2,0]],['p34_capture_v3',[1,2,3,0]]])for(const [i,t] of ['capture','thread','message','complete_body'].entries()){
  await db.exec('CREATE TABLE '+n+'.'+t+'(id int PRIMARY KEY)');for(let j=1;j<=counts[i];j++)await db.query('INSERT INTO '+n+'.'+t+' VALUES($1)',[j])
 }
 const before=await existingSchemas();
 await db.exec(file('./schema.review.sql'));
 const now=await existingSchemas();assert.deepEqual(now.filter(n=>!before.includes(n)),[ns]);assert.deepEqual(now.filter(n=>n!==ns),before);
 check(true,'generic DDL compiles; only separate namespace added');
 const inventory=await db.query("SELECT c.relname,pg_get_userbyid(c.relowner) AS owner FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=$1 AND c.relkind='r' ORDER BY 1",[ns]);
 assert.deepEqual(inventory.rows.map(x=>x.relname),names.slice().sort());assert(inventory.rows.every(x=>x.owner==='p34_fixture_owner'));
 const forbidden=await db.query("SELECT count(*)::int AS n FROM information_schema.columns WHERE table_schema=$1 AND column_name IN ('body_text','body','raw_body','source_title','conversation_id','message_id','file_url')",[ns]);check(forbidden.rows[0].n===0,'eight exact metadata-only tables, dedicated owner, no raw-body/ID columns');
 for(const n of names)for(const r of P.rows[n])await insert(n,r);
 await readOnly();check(true,'exact native all-table row hashes, aggregate payload, six states and prior count parity');
 const wrong=await summary(sha('wrong-capture'));check(Number(wrong.matching_snapshots)===0&&Number(wrong.all_snapshots)===1&&wrong.snapshot_payload_sha===null,'foreign capture pin yields no matching snapshot');
 const complete=P.rows.source_version.find(r=>r.content_state==='COMPLETE_VISIBLE');
 const clone=(n,r,changes)=>rehash(n,{...r,...changes});
 const tryInsert=async(n,r,code,label)=>{await assert.rejects(insert(n,r),e=>e.code===code);check(true,label)};
 await tryInsert('source_version',{...complete,row_sha:sha('forged-row'),version_key:sha('forged-version'),source_message_id_sha:sha('forged-message')},'23514','forged row hash rejected by SQL CHECK');
 await tryInsert('source_version',clone('source_version',complete,{version_key:sha('null-byte-version'),source_message_id_sha:sha('null-byte-msg'),complete_body_bytes:null}),'23514','complete hash without byte size rejected (NULL check regression)');
 await tryInsert('source_version',clone('source_version',complete,{version_key:sha('foreign-version'),source_message_id_sha:sha('foreign-message'),capture_sha:sha('foreign-capture')}),'23503','foreign capture version FK denied');
 const held=P.rows.source_thread.find(x=>x.visibility_state==='HELD_UNAVAILABLE');
 await tryInsert('source_thread',clone('source_thread',held,{thread_key:sha('held-with-pages'),source_conversation_id_sha:sha('held-bad-conversation'),page_count:1}),'23514','held thread nonzero declared pages rejected');
 await tryInsert('attachment_observation',clone('attachment_observation',P.rows.attachment_observation[0],{attachment_key:sha('recovered-attachment'),body_recovered:true}),'23514','attachment body-recovery claim denied');
 await tryInsert('original_duplicate_ref',clone('original_duplicate_ref',P.rows.original_duplicate_ref[0],{raw_body_stored:true}),'23514','duplicate raw body claim denied');
 await tryInsert('snapshot',clone('snapshot',s,{capture_sha:sha('active-snapshot'),active:true}),'23514','active/assignment authority forbidden');
 await tryInsert('fragment_occurrence',clone('fragment_occurrence',P.rows.fragment_occurrence[0],{occurrence_key:sha('duplicate-ordinal')}),'23505','duplicate page ordinal denied');
 for(const q of ['UPDATE '+table('snapshot')+' SET active=false','DELETE FROM '+table('source_version')+' WHERE false','TRUNCATE '+table('attachment_observation')])await denied(q,[],'55000','owner UPDATE/DELETE/TRUNCATE immutable statement denied');
 // A locally rehashed extra child can pass a table-local FK; the required aggregate readback detects it.
 await db.exec('BEGIN');
 try{await insert('source_page',clone('source_page',page,{thread_key:held.thread_key,page_key:sha('held-page-forgery'),page_no:1,request_cursor_sha:null,returned_occurrences:0,previous_cursor_sha:null}));const r=await summary();check(Number(r.bad_threads)>0&&r.actual_payload_sha!==s.projection_payload_sha,'held child parity forgery detected by native verifier');}finally{await db.exec('ROLLBACK')}
 await readOnly();
 // Owner-only ACL: ordinary dashboard and unrelated fixture role cannot access schema/functions/tables.
 await db.exec('RESET ROLE');
 for(const role of ['p34_dashboard_reader','p34_unrelated_fixture']){
  const acl=await db.query("SELECT has_schema_privilege($1,$2,'USAGE') AS usage,has_table_privilege($1,$3,'SELECT') AS table_read,has_function_privilege($1,$4,'EXECUTE') AS fn",[role,ns,table('snapshot'),ns+'.reject_mutation()']);assert.deepEqual(acl.rows[0],{usage:false,table_read:false,fn:false});
  await db.exec('SET ROLE '+role);
  await denied('SELECT * FROM '+table('snapshot'),[],'42501',role+' read denied');
  await denied('INSERT INTO '+table('snapshot')+' DEFAULT VALUES',[],'42501',role+' write denied');
  await db.exec('RESET ROLE')
 }
 await db.exec('SET ROLE p34_fixture_owner');await readOnly();
 // PostgreSQL 17 aclexplode rejects zero-dimensional empty arrays. Exact guard
 // converts both absent per-column ACL and explicit empty ACL to SQL NULL only.
 const aclEmpty=await db.query("SELECT count(*)::int AS n FROM (VALUES(NULL::aclitem[]),('{}'::aclitem[])) x(acl) CROSS JOIN LATERAL aclexplode(CASE WHEN cardinality(x.acl)>0 THEN x.acl ELSE NULL::aclitem[] END) a");
 const nullColumns=await db.query("SELECT count(*)::int AS n FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=$1 AND c.relkind='r' AND a.attnum>0 AND NOT a.attisdropped AND a.attacl IS NULL",[ns]);
 check(aclEmpty.rows[0].n===0&&nullColumns.rows[0].n>0,'NULL and zero-dimensional empty ACL have no explicit grant');
 const schemaSql=file('./schema.review.sql'),aclGuard=schemaSql.slice(schemaSql.indexOf('DO $acl$'));
 assert(aclGuard.startsWith('DO $acl$')&&aclGuard.trim().endsWith('$acl$;'));
 for(const [grant,counter,label] of [
  ['GRANT USAGE ON SCHEMA '+ns+' TO p34_unrelated_fixture','bad_schema_acl','schema'],
  ['GRANT SELECT ON '+table('snapshot')+' TO p34_unrelated_fixture','bad_table_acl','table'],
  ['GRANT SELECT (capture_sha) ON '+table('snapshot')+' TO p34_unrelated_fixture','bad_column_acl','column'],
  ['GRANT EXECUTE ON FUNCTION '+ns+'.reject_mutation() TO p34_unrelated_fixture','bad_function_acl','function']
 ]){
  await db.exec('BEGIN');try{
   await db.exec(grant);
   const r=await summary();assert.equal(Number(r[counter]),1);
   for(const k of ['bad_schema_acl','bad_table_acl','bad_column_acl','bad_function_acl'])if(k!==counter)assert.equal(Number(r[k]),0);
   await assert.rejects(db.exec(aclGuard),e=>e.code==='42501');
   check(true,'explicit nonowner '+label+' ACL detected by readback and rejected by exact installer guard');
  }finally{await db.exec('ROLLBACK')}
  await readOnly()
 }
 // No CASCADE: a deliberate independent dependency blocks rollback and leaves reviewed data intact.
 assert(!/\bCASCADE\b/i.test(rollback.replace(/^--.*$/gm,'')));
 await db.exec('CREATE VIEW p34.fixture_dependency AS SELECT capture_sha FROM '+table('snapshot'));
 await db.exec('BEGIN');try{await assert.rejects(db.exec(rollback),e=>e.code==='2BP01');check(true,'rollback refuses unrelated dependent view without CASCADE')}finally{await db.exec('ROLLBACK')}
 await readOnly();
 await db.exec('DROP VIEW p34.fixture_dependency');
 await db.exec('BEGIN');await db.exec(rollback);await db.exec('COMMIT');
 assert.deepEqual(await existingSchemas(),before);
 const prior=await db.query('SELECT (SELECT count(*) FROM p34.conversations) AS a,(SELECT count(*) FROM p34.messages) AS b,(SELECT count(*) FROM p34_capture_v2.capture) AS c,(SELECT count(*) FROM p34_capture_v2.thread) AS d,(SELECT count(*) FROM p34_capture_v2.message) AS e,(SELECT count(*) FROM p34_capture_v2.complete_body) AS f,(SELECT count(*) FROM p34_capture_v3.capture) AS g,(SELECT count(*) FROM p34_capture_v3.thread) AS h,(SELECT count(*) FROM p34_capture_v3.message) AS i,(SELECT count(*) FROM p34_capture_v3.complete_body) AS j');
 assert.deepEqual(Object.values(prior.rows[0]).map(Number),priorValues);check(true,'exact review-only rollback removes all new objects; original and v2/v3 sentinels unchanged');
 console.log('P34 USERARCHIVE NATIVE PASS '+completed+' checks, synthetic only');
}finally{await db.close()}
