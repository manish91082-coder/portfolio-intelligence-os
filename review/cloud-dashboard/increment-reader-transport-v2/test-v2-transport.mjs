import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const {PGlite}=await import(pathToFileURL(process.env.PGLITE_MODULE).href),d=await PGlite.create(),A='p34_capture_v2';
const H=s=>createHash('sha256').update(s).digest('hex'),s=H('capture'),r=H('baseline'),c='00000000-0000-0000-0000-000000000001',m='00000000-0000-0000-0000-000000000002',o='00000000-0000-0000-0000-000000000003',batch=H('batch'),text='fictional',B=H(text);let checks=0;
const q=(s,p=[])=>d.query(s,p),deny=async(s,p=[])=>{await assert.rejects(()=>q(s,p));checks++},scalar=async(s,p=[])=>Object.values((await q(s,p)).rows[0])[0];
const call=`SELECT ${A}.ingest_complete_batch($1,$2::jsonb)`,payload=JSON.stringify([{ordinal:0,body_text:text}]);const owner=async()=>d.exec('SET SESSION AUTHORIZATION postgres'),writer=async()=>d.exec('SET SESSION AUTHORIZATION p34_increment_writer');
try{
 await d.exec("CREATE SCHEMA p34;CREATE TABLE p34.messages(id int);INSERT INTO p34.messages VALUES(1);CREATE TABLE p34.conversations(conversation_id text);INSERT INTO p34.conversations VALUES('old');CREATE TABLE p34.runtime_identity(singleton bool,project_id text,source_sha256 text);CREATE SCHEMA p34_increment;REVOKE ALL ON SCHEMA p34_increment FROM PUBLIC;CREATE TABLE p34_increment.capture(conversation_id text);CREATE TABLE p34_increment.transport_admission(enabled bool);CREATE ROLE p34_migration_writer NOLOGIN;CREATE ROLE p34_dashboard_reader LOGIN NOINHERIT;CREATE ROLE p34_increment_writer NOLOGIN NOINHERIT CONNECTION LIMIT 1 VALID UNTIL '1970-01-01';");
 await q("INSERT INTO p34.runtime_identity VALUES(true,'synthetic-project',$1)",[r]);
 await d.exec(fs.readFileSync(process.env.V2_SCHEMA,'utf8'));
 // Native disposable fixture MUST use the exact portfolio DB and untouched reviewed SQL.
 // Only the historical in-memory PGlite test substitutes its built-in postgres database.
 const transportSql=fs.readFileSync(new URL('increment002-transport.review.sql',import.meta.url),'utf8');
 const dbName=await scalar('SELECT current_database()');
 if(process.env.P34_NATIVE_SOCKET){assert.equal(dbName,'portfolio');await d.exec(transportSql)}
 else {assert.equal(dbName,'postgres');await d.exec(transportSql.replace("current_database()<>'portfolio'","current_database()<>'postgres'"))}
 await q(`INSERT INTO ${A}.capture VALUES($1,$2,$3)`,[s,r,H('manifest')]);await q(`INSERT INTO ${A}.thread VALUES($1,$2)`,[s,c]);await q(`INSERT INTO ${A}.page VALUES($1,$2,1,$3,$4,2)`,[s,c,H('page'),H('chunk')]);
 await q(`INSERT INTO ${A}.message VALUES($1,$2,$3,'user',now(),now(),'COMPLETE_VISIBLE',1),($1,$2,$4,'assistant',now(),now(),'OMITTED',1)`,[s,c,m,o]);
 await q(`INSERT INTO ${A}.fragment VALUES($1,$2,$3,1,0,0,9,$4,9,false),($1,$2,$5,1,1,0,3,$6,3,true)`,[s,c,m,B,o,H('abc')]);
 await q(`INSERT INTO ${A}.transport_control VALUES(true,$1,'synthetic-project',$2,1,1,1,1,2,2,1,1,0,1,now()+interval '30 minutes',false)`,[s,r]);
 await q(`INSERT INTO ${A}.body_plan VALUES($1,$2,$3,$4,0,$5,9)`,[s,c,m,batch,B]);
 assert.equal(await scalar(`SELECT ${A}.metadata_parity()`),true);checks++;
 await deny(call,[batch,payload]);
 await d.exec(`GRANT USAGE ON SCHEMA ${A} TO p34_increment_writer; GRANT EXECUTE ON FUNCTION ${A}.ingest_complete_batch(text,jsonb) TO p34_increment_writer;`);
 await d.exec("ALTER ROLE p34_increment_writer LOGIN VALID UNTIL '"+new Date(Date.now()+25*60000).toISOString()+"'");
 await writer();await deny(call,[batch,payload]);await owner();
 await q(`UPDATE ${A}.transport_control SET enabled=true`);
 await writer();await deny(call,[H('bad batch'),payload]);await deny(call,[batch,JSON.stringify([{ordinal:0,body_text:'wrongxxxx'}])]);await deny(call,[batch,JSON.stringify([{ordinal:0,body_text:text,role:'assistant'}])]);await deny(call,[batch,JSON.stringify([{ordinal:0.5,body_text:text}])]);
 await deny(`SELECT * FROM ${A}.complete_body`);await deny(`INSERT INTO ${A}.body_receipt VALUES($1,$2,1,now())`,[batch,s]);await owner();
 await q("INSERT INTO p34_increment.capture VALUES($1)",[c]);await writer();await deny(call,[batch,payload]);await owner();await q("DELETE FROM p34_increment.capture");
 await q("UPDATE p34.runtime_identity SET source_sha256=$1",[H('wrong')]);await writer();await deny(call,[batch,payload]);await owner();await q("UPDATE p34.runtime_identity SET source_sha256=$1",[r]);
 await writer();await d.exec('BEGIN');assert.equal((await q(call,[batch,payload])).rows[0].ingest_complete_batch.status,'DORMANT_VERIFIED');await d.exec('ROLLBACK');await owner();assert.equal(Number(await scalar(`SELECT count(*) FROM ${A}.body_receipt`)),0);checks++;
 await writer();assert.equal((await q(call,[batch,payload])).rows[0].ingest_complete_batch.verified_rows,1);assert.equal((await q(call,[batch,payload])).rows[0].ingest_complete_batch.verified_rows,1);checks++;await deny(call,[batch,JSON.stringify([{ordinal:0,body_text:'wrongxxxx'}])]);await owner();
 assert.equal(Number(await scalar(`SELECT count(*) FROM ${A}.complete_body`)),1);assert.equal(Number(await scalar(`SELECT count(*) FROM ${A}.body_receipt`)),1);checks++;
 await q(`UPDATE ${A}.transport_control SET enabled=false`);await d.exec(`REVOKE EXECUTE ON FUNCTION ${A}.ingest_complete_batch(text,jsonb) FROM p34_increment_writer;REVOKE USAGE ON SCHEMA ${A} FROM p34_increment_writer;ALTER ROLE p34_increment_writer NOLOGIN VALID UNTIL '1970-01-01';`);
 const digest=await scalar(`SELECT ${A}.rowset_digest($1)`,[s]);
 await d.exec('BEGIN ISOLATION LEVEL SERIALIZABLE');await deny(`INSERT INTO ${A}.owner_admission VALUES($1,$2,$3)`,[s,H('owner receipt'),H('wrong rowset')]);await d.exec('ROLLBACK');
 await d.exec('BEGIN ISOLATION LEVEL SERIALIZABLE');await q(`INSERT INTO ${A}.owner_admission VALUES($1,$2,$3)`,[s,H('owner receipt'),digest]);await d.exec('COMMIT');checks++;
 await deny(`INSERT INTO ${A}.message VALUES($1,$2,'00000000-0000-0000-0000-000000000004','user',now(),now(),'OMITTED',1)`,[s,c]);
 await d.exec('SET SESSION AUTHORIZATION p34_dashboard_reader');await deny(`SELECT * FROM ${A}.complete_body`);
 console.log('V2 complete-only transport synthetic PASS',checks);
}catch(e){console.error('SYNTHETIC_FAILED',e.code??e.name,e.message);process.exitCode=1}finally{await d.close()}
