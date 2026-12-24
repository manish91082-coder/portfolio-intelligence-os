export function createClient(config, fetcher=fetch) {
 const endpoint = value => {const u=new URL(value);if(u.protocol!=='https:'||u.username||u.password||u.search||u.hash)throw Error('Invalid endpoint');return u.href.replace(/\/$/,'');};
 const AUTH=endpoint(config.auth), API=endpoint(config.api), callbackURL=endpoint(config.callback)+'/';
 const tables={projects:'project_registry',conversations:'conversations',messages:'messages'};
 let token=null, epoch=0;
 async function auth(path,options={}){const r=await fetcher(AUTH+path,{...options,credentials:'include',cache:'no-store',redirect:'error'});if(!r.ok)throw Error('Authentication failed: '+r.status);return r.json();}
 return {
 async login(email){return auth('/sign-in/magic-link',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,callbackURL})});},
 async session(){const g=++epoch;token=null;const s=await auth('/get-session');if(g!==epoch||!s?.user?.id)return false;const t=await auth('/token');if(g!==epoch)return false;if(typeof t?.token!=='string'||!t.token)throw Error('Missing token');token=t.token;return true;},
 async read(kind,page=0){if(!token)throw Error('Login required');if(!Object.hasOwn(tables,kind)||!Number.isSafeInteger(page)||page<0||page>100000)throw Error('Invalid request');const g=epoch,u=new URL(API+'/'+tables[kind]);u.searchParams.set('limit','100');u.searchParams.set('offset',String(page*100));u.searchParams.set('order',kind==='projects'?'project_id':kind==='messages'?'conversation_id,node_id':'conversation_id');const r=await fetcher(u,{headers:{Authorization:'Bearer '+token,'Accept-Profile':'p34'},cache:'no-store',redirect:'error'});if(g!==epoch)throw Error('Session changed');if(!r.ok){if(r.status===401||r.status===403){token=null;epoch++;}throw Error('Data request failed: '+r.status);}const rows=await r.json();if(g!==epoch||!token)throw Error('Session changed');if(!Array.isArray(rows))throw Error('Invalid response');return rows;},
 async logout(){epoch++;token=null;await auth('/sign-out',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});}
 };
}
