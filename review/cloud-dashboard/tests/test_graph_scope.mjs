import {readFileSync} from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const src=readFileSync(new URL('../public/app.js',import.meta.url),'utf8');const start=src.indexOf('function scopedNodes('),end=src.indexOf('function provenanceGraph(',start);assert(start>=0&&end>start);
const sandbox={};vm.createContext(sandbox);vm.runInContext(src.slice(start,end)+'\nthis.fn=scopedNodes;',sandbox);const test=sandbox.fn;
const base={scope:'approved_project',project_id:'P32',hash_verified:true,decision_status:'APPROVED_PRIMARY',conversation_id:'c',node_id:'n'};
const rows=[base,{...base,decision_status:'APPROVED_SECONDARY',node_id:'m'},{...base},{...base,project_id:'P26'},{...base,node_id:'unverified',hash_verified:false},{...base,scope:'global'},{...base,node_id:'bad',decision_status:'REJECTED'},{...base,node_id:''},{...base,node_id:'x'.repeat(201)},null];
assert.equal(test({evidence:rows},'P32').map(x=>x.node_id).join(','),'n,m');
assert.equal(test({evidence:rows},'P34').length,0);assert.equal(test({evidence:null},'P32').length,0);
assert.equal(test({evidence:Array.from({length:40},(_,i)=>({...base,node_id:String(i)}))},'P32').length,20);
console.log('PASS exact client graph projection: project/scope/hash/status/ID bound, duplicate omitted, 20-row page maximum');
