// Compatibility adapter for isolated synthetic native fixtures. No remote connections.
// This is not a database migration runner. Only explicit disposable Unix socket path + fixture database.
import {pathToFileURL} from 'node:url';
import {statSync} from 'node:fs';
import assert from 'node:assert/strict';
const socket=process.env.P34_NATIVE_SOCKET;
const database=process.env.P34_NATIVE_DATABASE;
const user=process.env.P34_NATIVE_USER;
const port=Number(process.env.P34_NATIVE_PORT);
const modulePath=process.env.P34_NATIVE_PG_MODULE;
if(!/^\/tmp\/p34-native-fixture-[a-zA-Z0-9]+$/.test(socket??'')||!/^(p34_fixture_(attachments|intelligence|attachment_reader|increment_metadata)|portfolio)$/.test(database??'')||
   user!=='postgres'||!Number.isInteger(port)||port<1024||port>65535||!modulePath?.startsWith('/')) throw Error('explicit disposable native fixture parameters required');
const d=statSync(socket);assert(d.isDirectory());assert.equal(d.uid,process.getuid());assert.equal(d.mode&0o777,0o700);assert(statSync(socket+'/data').isDirectory());assert(statSync(socket+'/.s.PGSQL.'+port).isSocket());
const mod=await import(pathToFileURL(modulePath).href), Client=mod.Client??mod.default?.Client;
if(!Client)throw Error('pinned node-postgres module required');
export class PGlite {
 constructor(){
  this.client=new Client({host:socket,port,database,user,password:null,ssl:false,application_name:'p34-disposable-synthetic-fixture',connectionTimeoutMillis:5000,statement_timeout:15000});
  this.ready=(async()=>{
   await this.client.connect();
   const v=(await this.client.query("SELECT current_database() AS db, current_user AS actor, session_user AS sess, inet_server_addr() IS NULL AS socket_only,current_setting('server_version_num')::int AS version,current_setting('data_directory') AS data_dir,current_setting('listen_addresses') AS listens,(SELECT count(*) FROM pg_namespace WHERE nspname IN ('p34','p34_intelligence','p34_attachment_review','p34_project_evidence','p34_increment','p34_capture_v2','p34_capture_v3','p34_userarchive_review'))::int AS unexpected")).rows[0];
   assert.deepEqual([v.db,v.actor,v.sess,v.socket_only,v.unexpected],[database,user,user,true,0]);assert.equal(v.version,170012,'exact PG17.12 required');assert.equal(v.data_dir,socket+'/data');assert.equal(v.listens,'');
   console.log('NATIVE_PG17_12_FIXTURE_ADAPTER: verified disposable Unix socket and empty synthetic schema');
  })();
 }
 static async create(){const d=new PGlite();await d.ready;return d;}
 async query(sql,params=[]){await this.ready;return this.client.query(sql,params);}
 async exec(sql){await this.ready;return this.client.query(sql);}
 async close(){try{await this.ready;}finally{await this.client.end();}}
}
