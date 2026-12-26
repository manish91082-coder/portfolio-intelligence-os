// Native fixture only; local socket and exact PG17.12. Not an application adapter.
import {pathToFileURL} from 'node:url';import {statSync} from 'node:fs';import assert from 'node:assert/strict';
const socket=process.env.P34_NATIVE_SOCKET,database=process.env.P34_NATIVE_DATABASE,user=process.env.P34_NATIVE_USER,port=Number(process.env.P34_NATIVE_PORT),modulePath=process.env.P34_NATIVE_PG_MODULE;
if(!/^\/tmp\/p34-v3-native-[a-zA-Z0-9]+$/.test(socket??'')||!/^p34_fixture_capture_v3(_race)?$/.test(database??'')||user!=='p34_fixture_owner'||port!==55439||!modulePath?.startsWith('/'))throw Error('explicit isolated fixture required');
assert(statSync(socket).isDirectory());assert(statSync(socket+'/.s.PGSQL.'+port).isSocket());
const mod=await import(pathToFileURL(modulePath).href),Client=mod.Client??mod.default?.Client;if(!Client)throw Error('pinned pg module required');
export async function connect({empty=false,label='owner'}={}){
 const c=new Client({host:socket,port,database,user,password:null,ssl:false,application_name:'p34-v3-fixture-'+label,connectionTimeoutMillis:5000,statement_timeout:20000});await c.connect();
 try{const r=(await c.query("SELECT current_database() db,current_user actor,session_user sess,inet_server_addr() IS NULL socket_only,current_setting('server_version_num')::int version,(SELECT count(*) FROM pg_namespace WHERE nspname IN ('p34','p34_capture_v3'))::int existing")).rows[0];
 assert.deepEqual([r.db,r.actor,r.sess,r.socket_only,r.version],[database,user,user,true,170012]);if(empty)assert.equal(r.existing,0);return c;
 }catch(e){await c.end();throw e;}
}
export class PGlite{static async create(){const d=new PGlite();d.client=await connect({empty:true});return d;}query(s,p=[]){return this.client.query(s,p);}exec(s){return this.client.query(s);}close(){return this.client.end();}}
