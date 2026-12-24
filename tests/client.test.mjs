import {test} from 'node:test';import assert from 'node:assert/strict';import {createClient} from '../src/client.mjs';
const config={auth:'https://auth.example.invalid',api:'https://api.example.invalid',callback:'https://dashboard.example.invalid'};
const response=(x,status=200)=>new Response(JSON.stringify(x),{status});
function fixture(){const calls=[];let deny=false;const c=createClient(config,async(u,o)=>{calls.push([String(u),o]);if(String(u).endsWith('/get-session'))return response({user:{id:'test'}});if(String(u).endsWith('/token'))return response({token:'synthetic'});return deny?response({},403):response([])});return {c,calls,deny:()=>deny=true};}
test('signed out fails closed',async()=>{const {c,calls}=fixture();await assert.rejects(c.read('messages'));assert.equal(calls.length,0)});
test('session and pagination',async()=>{const {c,calls}=fixture();assert.equal(await c.session(),true);await c.read('projects',2);assert.match(calls.at(-1)[0],/offset=200/);assert.equal(calls.at(-1)[1].headers.Authorization,'Bearer synthetic')});
test('allowlist',async()=>{const {c}=fixture();await c.session();await assert.rejects(c.read('runtime_identity'));await assert.rejects(c.read('messages',-1))});
test('logout clears token',async()=>{const {c}=fixture();await c.session();await c.logout();await assert.rejects(c.read('messages'))});
test('403 clears token',async()=>{const {c,deny}=fixture();await c.session();deny();await assert.rejects(c.read('messages'));await assert.rejects(c.read('messages'),/Login required/)});
test('magic link fixed callback',async()=>{const {c,calls}=fixture();await c.login('test@example.invalid');assert.equal(JSON.parse(calls[0][1].body).callbackURL,'https://dashboard.example.invalid/')});
test('reject insecure endpoint',()=>assert.throws(()=>createClient({...config,auth:'http://auth.example.invalid'})));

test('missing token fails closed',async()=>{const c=createClient(config,async u=>response(String(u).endsWith('/get-session')?{user:{id:'test'}}:{}));await assert.rejects(c.session(),/Missing token/);await assert.rejects(c.read('projects'),/Login required/);});
test('prototype names rejected',async()=>{const {c}=fixture();await c.session();await assert.rejects(c.read('constructor'));await assert.rejects(c.read('__proto__'));});
test('logout invalidates in-flight read',async()=>{let release;const pending=new Promise(resolve=>{release=resolve});const c=createClient(config,async u=>{const s=String(u);if(s.endsWith('/get-session'))return response({user:{id:'test'}});if(s.endsWith('/token'))return response({token:'synthetic'});if(s.endsWith('/sign-out'))return response({});return pending;});await c.session();const read=c.read('messages');await c.logout();release(response([]));await assert.rejects(read,/Session changed/);});
