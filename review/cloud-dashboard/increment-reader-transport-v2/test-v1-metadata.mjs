import fs from 'node:fs';import {pathToFileURL} from 'node:url';import assert from 'node:assert/strict';import {createHash} from 'node:crypto';
const {PGlite}=await import(pathToFileURL(process.env.PGLITE_MODULE).href),d=await PGlite.create(),A='p34_increment';const H=s=>createHash('sha256').update(s).digest('hex');
const f=H('fixture'),r=H('runtime'),cap=H('capture'),cid='00000000-0000-0000-0000-000000000001';let checks=0;
const q=(s,p=[])=>d.query(s,p),deny=async(s,p=[])=>{await assert.rejects(()=>q(s,p));checks++},scalar=async(s,p=[])=>Object.values((await q(s,p)).rows[0])[0];
try{
 await d.exec("CREATE SCHEMA p34;CREATE TABLE p34.messages(id int);CREATE TABLE p34.runtime_identity(singleton bool,project_id text,source_sha256 text);CREATE ROLE p34_dashboard_reader LOGIN NOINHERIT; CREATE ROLE outsider NOLOGIN;");
 await q("INSERT INTO p34.runtime_identity VALUES(true,'synthetic-project',$1)",[r]);
 await d.exec(fs.readFileSync(process.env.V1_SCHEMA,'utf8'));
 await d.exec(fs.readFileSync(new URL('increment001-metadata.review.sql',import.meta.url),'utf8'));
 await q(`INSERT INTO ${A}.capture VALUES($1,$2,'Fictional Capture',now(),$3,$4,true,1,2,'CONNECTOR_VISIBLE_TEXT')`,[cap,cid,H('file'),H('cursor')]);
 for(const [mid,role,text,trunc,ordinal] of [['m1','user','fictional one',false,0],['m2','assistant','fictional partial',true,1]]){
 const b=H(text),v=await scalar(`SELECT ${A}.version_digest($1,$2,$3,100,$4,$5,$6)`,[cid,mid,role,b,text.length,trunc]);
 await q(`INSERT INTO ${A}.stable_message VALUES($1,$2,$3,100)`,[cid,mid,role]);
 await q(`INSERT INTO ${A}.observation VALUES($1,$2,$3,$4,100,$5,$6,$7,$8,'CONNECTOR_VISIBLE_TEXT')`,[cid,mid,v,role,text,b,text.length,trunc]);
 await q(`INSERT INTO ${A}.capture_ref VALUES($1,$2,$3,$4,$5,1)`,[cap,cid,mid,v,ordinal]);
 }
 await assert.rejects(()=>d.exec(fs.readFileSync(new URL('increment001-grants.review.sql',import.meta.url),'utf8')));checks++;
 await q(`INSERT INTO ${A}.manifest VALUES(true,$1,$2,'synthetic-project',1,2,2,2,$3)`,[f,r,H('coverage')]);
 await q(`INSERT INTO ${A}.admitted_capture VALUES(true,$1)`,[cap]);
 await d.exec(fs.readFileSync(new URL('increment001-grants.review.sql',import.meta.url),'utf8'));
 await d.exec('SET ROLE p34_dashboard_reader');assert.equal((await q(`SELECT * FROM ${A}.reader_metadata_summary($1)`,[f])).rows.length,0);checks++;await d.exec('RESET ROLE');
 await d.exec('SET SESSION AUTHORIZATION p34_dashboard_reader');
 let x=(await q(`SELECT * FROM ${A}.reader_metadata_summary($1)`,[f])).rows[0];assert.deepEqual(Object.values(x).map(Number),[1,2,2,1]);checks++;
 let p=(await q(`SELECT * FROM ${A}.reader_metadata_page($1,$2,NULL,NULL,1)`,[f,cid])).rows;assert.equal(p.length,1);
 assert.deepEqual(Object.keys(p[0]),['message_id','observed_version_sha256','author_role','source_created_at_ms','representation','connector_truncated','body_utf8_bytes']);checks++;
 let n=(await q(`SELECT * FROM ${A}.reader_metadata_page($1,$2,$3,$4,1)`,[f,cid,p[0].message_id,p[0].observed_version_sha256])).rows;assert.equal(n.length,1);assert.equal(n[0].connector_truncated,true);checks++;
 assert.equal((await q(`SELECT * FROM ${A}.reader_metadata_page($1,$2,NULL,NULL,101)`,[f,cid])).rows.length,0);checks++;
 assert.equal((await q(`SELECT * FROM ${A}.reader_metadata_page($1,'foreign')`,[f])).rows.length,0);checks++;
 assert.equal((await q(`SELECT * FROM ${A}.reader_metadata_summary($1)`,[H('wrong')])).rows.length,0);checks++;
 await deny(`SELECT * FROM ${A}.verified_visible_nodes`);await deny(`SELECT * FROM ${A}.observation`);await deny(`SELECT ${A}.reader_metadata_context($1)`,[f]);await deny(`UPDATE ${A}.observation SET body_text='x'`);
 await d.exec('SET SESSION AUTHORIZATION postgres');await q("UPDATE p34.runtime_identity SET source_sha256=$1",[H('mismatch')]);
 await d.exec('SET SESSION AUTHORIZATION p34_dashboard_reader');assert.equal((await q(`SELECT * FROM ${A}.reader_metadata_summary($1)`,[f])).rows.length,0);checks++;
 console.log('V1 metadata-only reader synthetic PASS',checks);
}catch(e){console.error('SYNTHETIC_FAILED',e.code??e.name,e.message);process.exitCode=1}finally{await d.close()}
