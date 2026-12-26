'use strict';
const $=id=>document.getElementById(id);
async function call(b){const r=await fetch('/api/portfolio',{method:'POST',credentials:'same-origin',cache:'no-store',redirect:'error',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});if(!r.ok)throw Error('Denied');return r.json()}
$('send').onclick=async()=>{if(!$('email').reportValidity())return;$('send').disabled=true;try{await call({action:'signin-code-send',email:$('email').value});$('status').textContent='अनुरोध स्वीकार। ईमेल देखें। / Request accepted. Check your email.'}catch{$('status').textContent='सेवा अभी उपलब्ध नहीं / Service unavailable'}finally{$('send').disabled=false}};
$('confirm').onsubmit=async e=>{e.preventDefault();if(!$('email').reportValidity())return;const otp=$('otp').value;$('otp').value='';e.submitter.disabled=true;try{const d=await call({action:'signin-code-confirm',email:$('email').value,otp});if(d.status!=='AUTHENTICATED')throw Error('denied');location.replace('/')}catch{$('status').textContent='कोड या अनुमति सही नहीं / Code or access denied'}finally{e.submitter.disabled=false}};
window.addEventListener('pagehide',()=>{$('email').value='';$('otp').value=''});
