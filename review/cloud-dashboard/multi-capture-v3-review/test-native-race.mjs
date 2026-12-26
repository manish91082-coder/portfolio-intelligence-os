import fs from 'node:fs';import assert from 'node:assert/strict';import {createHash} from 'node:crypto';import {connect} from './native-v3-adapter.mjs';
const A='p34_capture_v3',H=s=>createHash('sha256').update(s).digest('hex'),id=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0'),base=H('fictional baseline'),project='fictional',batch=H('same batch digest'),body='fictional content',t='2026-01-01T00:00:00Z';
const c1=await connect({empty:true,label:'one'}),clients=[c1];let checks=0;
const one=async(c,s,p=[])=>Object.values((await c.query(s,p)).rows[0])[0];
const eq=async(x,y)=>{assert.deepEqual(await x,y);checks++};
const deny=async(fn)=>{let failed=false;try{await fn()}catch{failed=true}assert(failed);checks++};
const stage=(c,s,table,r)=>one(c,'SELECT '+A+'.stage_metadata($1,$2,$3::jsonb)',[s,table,JSON.stringify(r)]);
const ingest=(c,s)=>one(c,'SELECT '+A+'.ingest_complete($1,$2,$3::jsonb)',[s,batch,JSON.stringify([{ordinal:0,body_text:body}])]);
const waitForLock=async(observer,pid)=>{const stop=Date.now()+5000;while(Date.now()<stop){if(await one(observer,"SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE pid=$1 AND wait_event_type='Lock')",[pid])){checks++;return;}await new Promise(r=>setTimeout(r,25));}throw Error('expected actual native lock wait was not observed');};
const scope=i=>H('fictional capture '+i);
const seed=async(c,i)=>{const s=scope(i),cid=id(i),mid=id(i+100);
 await eq(stage(c,s,'capture',[{capture_sha:s,baseline_sha:base,manifest_sha:H('manifest '+i),source_project:project,source_mode:'FLAT_VISIBLE',expected_threads:1,expected_messages:1,expected_complete:1,expected_omitted:0,expected_pages:0,expected_fragments:0,expected_attachments:0,expected_batches:1}]),1);
 await eq(stage(c,s,'thread',[{capture_sha:s,conversation_id:cid,source_file_sha:H('file '+i)}]),1);
 await eq(stage(c,s,'message',[{capture_sha:s,conversation_id:cid,message_id:mid,role:'user',created_at:t,updated_at:null,content_state:'COMPLETE_VISIBLE',observed_fragments:1}]),1);
 await eq(stage(c,s,'flat_observation',[{capture_sha:s,conversation_id:cid,message_id:mid,source_ordinal:0,observed_version_sha:H('version '+i),observed_sha:H(body),observed_bytes:Buffer.byteLength(body)}]),1);
 await eq(stage(c,s,'body_plan',[{capture_sha:s,conversation_id:cid,message_id:mid,batch_sha:batch,ordinal:0,expected_sha:H(body),byte_size:Buffer.byteLength(body)}]),1);
 await eq(one(c,'SELECT '+A+'.metadata_parity($1)',[s]),true);
};
try{
 await c1.query("CREATE SCHEMA p34;CREATE TABLE p34.messages(id int);CREATE TABLE p34.conversations(conversation_id text);CREATE TABLE p34.runtime_identity(singleton bool,project_id text,source_sha256 text);CREATE SCHEMA p34_increment;CREATE TABLE p34_increment.capture(conversation_id text);CREATE SCHEMA p34_capture_v2;CREATE TABLE p34_capture_v2.thread(conversation_id uuid);CREATE ROLE p34_v3_outsider NOLOGIN;");
 await c1.query("INSERT INTO p34.runtime_identity VALUES(true,$1,$2)",[project,base]);await c1.query(fs.readFileSync(new URL('schema.review.sql',import.meta.url),'utf8'));
 const c2=await connect({label:'two'}),c3=await connect({label:'three'});clients.push(c2,c3);
 const p2=await one(c2,'SELECT pg_backend_pid()');await seed(c1,1);await seed(c1,2);
 // First transaction owns one capture lock and will commit. Concurrent same-capture exact replay waits, different capture proceeds.
 await c1.query('BEGIN');await eq((await ingest(c1,scope(1))).verified_rows,1);
 const overlap=ingest(c2,scope(1)).then(x=>({ok:true,x}),()=>({ok:false}));await waitForLock(c3,p2);
 await eq((await ingest(c3,scope(2))).verified_rows,1);
 await c1.query('COMMIT');const replay=await overlap;assert.equal(replay.ok,true);await eq(replay.x.verified_rows,1);
 await eq(one(c3,'SELECT count(*)::int FROM '+A+'.complete_body'),2);await eq(one(c3,'SELECT count(*)::int FROM '+A+'.body_receipt'),2);
 // Rollback releases lock, waiting exact write succeeds once without phantom partial.
 await seed(c1,3);await c1.query('BEGIN');await eq((await ingest(c1,scope(3))).verified_rows,1);
 const rollbackReplay=ingest(c2,scope(3)).then(x=>({ok:true,x}),()=>({ok:false}));await waitForLock(c3,p2);await c1.query('ROLLBACK');
 const done=await rollbackReplay;assert.equal(done.ok,true);await eq(done.x.verified_rows,1);
 await eq(one(c3,'SELECT count(*)::int FROM '+A+'.complete_body WHERE capture_sha=$1',[scope(3)]),1);await eq(one(c3,'SELECT count(*)::int FROM '+A+'.body_receipt WHERE capture_sha=$1',[scope(3)]),1);
 // Sealing locks capture before an exact concurrent write; after seal commit waiting read-committed request denies rather than mutating.
 await c1.query('BEGIN ISOLATION LEVEL SERIALIZABLE');const digest=await one(c1,'SELECT '+A+'.rowset_digest($1)',[scope(1)]);
 await c1.query('INSERT INTO '+A+'.owner_admission VALUES($1,$2,$3)',[scope(1),H('fictional reviewer receipt'),digest]);
 const sealRace=ingest(c2,scope(1)).then(()=>false,()=>true);await waitForLock(c3,p2);await c1.query('COMMIT');await eq(sealRace,true);
 await eq(one(c3,'SELECT '+A+'.rowset_digest($1)',[scope(1)]),digest);
 await eq(one(c3,'SELECT count(*)::int FROM '+A+'.owner_admission'),1);await eq(one(c3,'SELECT count(*)::int FROM '+A+'.complete_body'),3);
 // Independent actual ACL denial plus owner-only guard even if synthetic fixture accidentally grants EXECUTE/USAGE.
 await c1.query('SET SESSION AUTHORIZATION p34_v3_outsider');
 await deny(()=>c1.query('SELECT * FROM '+A+'.complete_body'));await deny(()=>ingest(c1,scope(2)));await c1.query('RESET SESSION AUTHORIZATION');
 await c1.query('GRANT USAGE ON SCHEMA '+A+' TO p34_v3_outsider;GRANT EXECUTE ON FUNCTION '+A+'.ingest_complete('+A+'.sha,'+A+'.sha,jsonb) TO p34_v3_outsider;GRANT EXECUTE ON FUNCTION '+A+'.owner_only() TO p34_v3_outsider;SET SESSION AUTHORIZATION p34_v3_outsider;');
 await deny(()=>ingest(c1,scope(2)));await c1.query('RESET SESSION AUTHORIZATION');
 await c1.query('REVOKE EXECUTE ON FUNCTION '+A+'.ingest_complete('+A+'.sha,'+A+'.sha,jsonb),'+A+'.owner_only() FROM p34_v3_outsider;REVOKE USAGE ON SCHEMA '+A+' FROM p34_v3_outsider;');
 await eq(one(c1,"SELECT has_schema_privilege('p34_v3_outsider','p34_capture_v3','USAGE')"),false);
 console.log('P34 native PG17.12 v3 concurrent capture/rollback/seal/ACL checks PASS',checks);
}catch(e){console.error('NATIVE_V3_FAIL',e.code??e.name);process.exitCode=1;}finally{await Promise.allSettled(clients.map(c=>c.end()));}