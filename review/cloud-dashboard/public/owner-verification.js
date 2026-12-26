'use strict';
const $=id=>document.getElementById(id);
const status=s=>$('state').textContent=s;
async function api(b){const r=await fetch('/api/portfolio',{method:'POST',credentials:'same-origin',cache:'no-store',redirect:'error',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});if(!r.ok)throw Error('अनुमति नहीं या सेवा बंद / Denied or unavailable');return r.json();}
function clean(){$('otp').value='';$('password').value=''}
function setActive(v){$('controls').hidden=v;$('logout').hidden=!v;clean();}
async function action(b,button,onSuccess){button.disabled=true;try{onSuccess(await api(b))}catch{status('अनुमति नहीं या सेवा बंद; कोई स्वतः पुनः प्रयास नहीं / Denied or unavailable; no automatic retry')}finally{button.disabled=false;clean()}}
$('send').onclick=()=>action({action:'verification-send',email:$('email').value},$('send'),d=>status(d.status==='CODE_REQUEST_ACCEPTED'?'कोड अनुरोध स्वीकार / Code request accepted':'कोड पुष्टि नहीं / Code not confirmed'));
$('verify').onsubmit=e=>{e.preventDefault();action({action:'verification-confirm',email:$('email').value,otp:$('otp').value},e.submitter,d=>status(d.status==='VERIFICATION_SUBMITTED_SIGN_IN'?'अब मौजूदा पासवर्ड से साइन इन करें / Sign in with existing password':'सत्यापन पुष्टि नहीं / Verification not confirmed'));};
$('login').onsubmit=e=>{e.preventDefault();action({action:'login',email:$('email').value,password:$('password').value},e.submitter,d=>{if(d.status==='AUTHENTICATED'){setActive(true);status('पहचान सत्यापित; निजी डेटा बंद / Identity verified; private data closed')}});};
$('logout').onclick=()=>action({action:'logout'},$('logout'),d=>{if(d.status==='SIGNED_OUT'){setActive(false);status('साइन आउट / Signed out')}});
window.addEventListener('pagehide',()=>{clean();$('email').value='';$('controls').hidden=true;$('logout').hidden=true;});
(async()=>{try{const d=await api({action:'commissioning-mode'});if(d.status!=='OWNER_VERIFICATION_ONLY')return;setActive(false);status('ईमेल सत्यापन के लिए तैयार / Ready for email verification');try{const s=await api({action:'session'});if(s.status==='AUTHENTICATED'){setActive(true);status('पहचान सत्यापित; निजी डेटा बंद / Identity verified; private data closed')}}catch{}}catch{status('कमिशनिंग बंद / Commissioning closed')}})();
