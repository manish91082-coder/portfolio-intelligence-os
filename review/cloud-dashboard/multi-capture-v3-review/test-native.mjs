import assert from 'node:assert/strict';import {createHash} from 'node:crypto';import fs from 'node:fs';import {PGlite} from './native-v3-adapter.mjs';
const SQL=fs.readFileSync(new URL('schema.review.sql',import.meta.url),'utf8');
const H=s=>createHash('sha256').update(s).digest('hex'),A='p34_capture_v3',db=await PGlite.create(),q=(s,p=[])=>db.query(s,p),one=async(s,p=[])=>Object.values((await q(s,p)).rows[0])[0],id=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0');let checks=0;
const cap1=H('flat'),cap2=H('raw'),baseline=H('base'),b=H('same-batch-label'),time='2026-01-01T00:00:00Z',words=['fictional complete one','fictional complete two'],mode=['FLAT_VISIBLE','RAW_PAGE'];
const yes=async(actual,expected)=>{assert.deepEqual(await actual,expected);checks++};
const deny=async(fn)=>{let denied=false;try{await fn()}catch{denied=true}assert(denied);checks++};
try{
 await db.exec("CREATE SCHEMA p34;CREATE TABLE p34.messages(id int);CREATE TABLE p34.conversations(conversation_id text);CREATE TABLE p34.runtime_identity(singleton bool,project_id text,source_sha256 text);CREATE SCHEMA p34_increment;CREATE TABLE p34_increment.capture(conversation_id text);CREATE SCHEMA p34_capture_v2;CREATE TABLE p34_capture_v2.thread(conversation_id uuid);CREATE ROLE outsider NOLOGIN;");
 await q("INSERT INTO p34.runtime_identity VALUES(true,'synthetic',$1)",[baseline]);
 await db.exec(SQL);
 const stage=(s,t,r)=>one('SELECT '+A+'.stage_metadata($1,$2,$3::jsonb)',[s,t,JSON.stringify(r)]);
 const ingest=(s,b,p)=>one('SELECT '+A+'.ingest_complete($1,$2,$3::jsonb)',[s,b,JSON.stringify(p)]);
 const parity=s=>one('SELECT '+A+'.metadata_parity($1)',[s]);
 const source=(s,i)=>({capture_sha:s,baseline_sha:baseline,manifest_sha:H('manifest'+i),source_project:'synthetic',source_mode:mode[i],expected_threads:1,expected_messages:2,expected_complete:1,expected_omitted:1,expected_pages:i===0?0:1,expected_fragments:i===0?0:3,expected_attachments:0,expected_batches:1});
 const thread=(s,i)=>({capture_sha:s,conversation_id:id(i+1),source_file_sha:H('file'+i)});
 const msg=(s,i,j)=>({capture_sha:s,conversation_id:id(i+1),message_id:id(10*i+j+11),role:j?'assistant':'user',created_at:time,updated_at:i?time:null,content_state:j?'OMITTED':'COMPLETE_VISIBLE',observed_fragments:i&&j?2:1});
 const plan=(s,i)=>({capture_sha:s,conversation_id:id(i+1),message_id:id(10*i+11),batch_sha:b,ordinal:0,expected_sha:H(words[i]),byte_size:Buffer.byteLength(words[i])});
 for(const [i,s] of [cap1,cap2].entries()){
 await yes(stage(s,'capture',[source(s,i)]),1);await yes(stage(s,'capture',[source(s,i)]),1);
 await yes(stage(s,'thread',[thread(s,i)]),1);await yes(stage(s,'thread',[thread(s,i)]),1);
 await yes(stage(s,'message',[msg(s,i,0),msg(s,i,1)]),2);await yes(stage(s,'message',[msg(s,i,0),msg(s,i,1)]),2);
 await deny(()=>stage(s,'message',[{...msg(s,i,0),content_state:'OMITTED'}]));
 if(!i){const flat=[0,1].map(j=>({capture_sha:s,conversation_id:id(i+1),message_id:id(10*i+j+11),source_ordinal:j,observed_version_sha:H('version'+j),observed_sha:H(j?'partial':words[i]),observed_bytes:Buffer.byteLength(j?'partial':words[i])}));await yes(stage(s,'flat_observation',flat),2);await yes(stage(s,'flat_observation',flat),2);await deny(()=>stage(s,'page',[{capture_sha:s,conversation_id:id(1),page_no:1,page_sha:H('p'),chunk_sha:H('c'),fragment_count:2}]));}
 else {const page={capture_sha:s,conversation_id:id(2),page_no:1,page_sha:H('p'),chunk_sha:H('c'),fragment_count:3};await yes(stage(s,'page',[page]),1);const fragments=[{capture_sha:s,conversation_id:id(2),message_id:id(21),page_no:1,ordinal:0,start_offset:0,end_offset:words[i].length,fragment_sha:H(words[i]),fragment_bytes:words[i].length,omitted:false},{capture_sha:s,conversation_id:id(2),message_id:id(22),page_no:1,ordinal:1,start_offset:0,end_offset:3,fragment_sha:H('abc'),fragment_bytes:3,omitted:true},{capture_sha:s,conversation_id:id(2),message_id:id(22),page_no:1,ordinal:2,start_offset:8,end_offset:11,fragment_sha:H('def'),fragment_bytes:3,omitted:true}];await yes(stage(s,'fragment',fragments),3);await yes(stage(s,'fragment',fragments),3);await deny(()=>stage(s,'flat_observation',[{capture_sha:s,conversation_id:id(2),message_id:id(21),source_ordinal:0,observed_version_sha:H('v'),observed_sha:H('abc'),observed_bytes:3}]));}
 await deny(()=>stage(s,'body_plan',[{...plan(s,i),message_id:id(10*i+12)}]));await yes(stage(s,'body_plan',[plan(s,i)]),1);await yes(stage(s,'body_plan',[plan(s,i)]),1);await yes(parity(s),true);
 }
 await deny(()=>stage(cap1,'thread',[thread(cap2,1)]));
 await deny(()=>stage(cap1,'thread',[{...thread(cap1,0),conversation_id:id(2)}]));
 await deny(()=>stage(cap1,'message',[{...msg(cap1,0,0),body_text:'forbidden'}]));
 await deny(()=>stage(cap1,'complete_body',[{}]));
 await deny(()=>ingest(cap1,b,[{ordinal:0,body_text:words[1]}]));
 await db.exec('BEGIN');await yes((await ingest(cap1,b,[{ordinal:0,body_text:words[0]}])).verified_rows,1);await db.exec('ROLLBACK');await yes(one('SELECT count(*)::int FROM '+A+'.complete_body'),0);
 await yes((await ingest(cap1,b,[{ordinal:0,body_text:words[0]}])).verified_rows,1);await yes((await ingest(cap1,b,[{ordinal:0,body_text:words[0]}])).verified_rows,1);
 await yes(one('SELECT count(*)::int FROM '+A+'.complete_body'),1);await yes(one('SELECT count(*)::int FROM '+A+'.complete_body WHERE capture_sha=$1',[cap2]),0);
 await yes((await ingest(cap2,b,[{ordinal:0,body_text:words[1]}])).verified_rows,1);
 await yes(one('SELECT count(*)::int FROM '+A+'.complete_body'),2);
 await q('INSERT INTO p34_capture_v2.thread VALUES($1)',[id(2)]);await yes(parity(cap2),false);await yes(parity(cap1),true);await q('DELETE FROM p34_capture_v2.thread');
 const digest=s=>one('SELECT '+A+'.rowset_digest($1)',[s]);
 const seal=(s,d)=>q('INSERT INTO '+A+'.owner_admission VALUES($1,$2,$3)',[s,H('fictional reviewer only'),d]);
 const old2=await digest(cap2);
 await deny(()=>seal(cap1,old2)); // wrong isolation first
 await db.exec('BEGIN ISOLATION LEVEL SERIALIZABLE');await deny(()=>seal(cap1,old2));await db.exec('ROLLBACK');
 await db.exec('BEGIN ISOLATION LEVEL SERIALIZABLE');await seal(cap1,await digest(cap1));await db.exec('COMMIT');checks++;
 await deny(()=>ingest(cap1,b,[{ordinal:0,body_text:words[0]}]));await deny(()=>stage(cap1,'message',[msg(cap1,0,0)]));await yes(digest(cap2),old2);
 await db.exec('BEGIN ISOLATION LEVEL SERIALIZABLE');await seal(cap2,await digest(cap2));await db.exec('COMMIT');checks++;
 await db.exec('SET ROLE outsider');await deny(()=>q('SELECT * FROM '+A+'.complete_body'));await deny(()=>q('SELECT '+A+'.rowset_digest($1)',[cap1]));await db.exec('RESET ROLE');
 await yes(one('SELECT count(*)::int FROM '+A+'.owner_admission'),2);
 await yes(one('SELECT count(*)::int FROM '+A+'.complete_body x JOIN '+A+'.message m USING(capture_sha,conversation_id,message_id) WHERE m.content_state=\'OMITTED\''),0);
 console.log('V3 synthetic checks PASS',checks);
}catch(e){console.error('V3_FAIL',e.code??e.name,e.message);process.exitCode=1}finally{await db.close()}